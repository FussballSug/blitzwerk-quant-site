"""Native interaction checks; optional locally, no change to CI dependencies."""
import pytest

pytest.importorskip('streamlit')
from streamlit.testing.v1 import AppTest


def app_for(page):
    app = AppTest.from_file('streamlit_app.py')
    app.query_params['page'] = page
    app.run()
    assert not app.exception
    return app


def test_beginner_study_paths_and_download():
    app = app_for('study')
    assert 'Start with the story' in app.header[0].value
    assert len(app.get('download_button')) == 1
    assert app.radio[0].value == 'Start here'
    assert any('What are we reading?' in x.label for x in app.expander)
    app.radio[0].set_value('The story of Paul').run()
    assert not app.exception
    assert len(app.subheader) == 6
    app.radio[0].set_value('Words, people, and places').run()
    app.selectbox[0].set_value('Gentile').run()
    assert any('not Jewish' in x.value for x in app.markdown)
    app.radio[0].set_value('Chapter-by-chapter notes').run()
    app.text_input[0].set_value('no_such_word_xyz').run()
    assert any('No matching notes' in x.value for x in app.info)
    app.text_input[0].set_value('resurrection').run()
    assert not app.exception
    assert not any('No matching notes' in x.value for x in app.info)


def test_five_question_round_submission_retry_and_reset():
    app = app_for('quiz')
    app.button[0].click().run()
    assert len(app.radio) == 5
    app.button[1].click().run()
    assert any('Answer every question' in x.value for x in app.warning)
    questions = app.session_state['study_round']
    for i, (radio, question) in enumerate(zip(app.radio, questions)):
        answer = question['answer'] if i else next(o for o in question['options'] if o != question['answer'])
        radio.set_value(answer)
    app.button[1].click().run()
    assert '4 / 5 correct' in app.subheader[0].value
    assert len(app.session_state['study_seen']) == 5
    next(button for button in app.button if button.label.startswith('Retry missed')).click().run()
    assert len(app.radio) == 1 and app.radio[0].value is None
    app.radio[0].set_value(app.session_state['study_round'][0]['answer'])
    app.button[1].click().run()
    assert '1 / 1 correct' in app.subheader[0].value
    seen = set(app.session_state['study_seen'])
    next(button for button in app.button if button.label == 'Next round').click().run()
    assert len(app.radio) == 5
    assert not seen.intersection(q['id'] for q in app.session_state['study_round'])
    assert all(r.value is None for r in app.radio)
    assert not app.exception
