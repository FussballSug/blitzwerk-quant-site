import random
import sys
from types import SimpleNamespace

import pytest

from study_content import QUESTIONS, SECTIONS
from study_quiz import SHORT_REASONS, VIDEOS, grade_round, make_round, start_round


def test_bank_is_complete_consistent_and_public_safe():
    assert len(QUESTIONS) == len(SHORT_REASONS) == 80
    assert len({q['id'] for q in QUESTIONS}) == len(QUESTIONS)
    assert {q['reference'] for q in QUESTIONS} == {s[1] for s in SECTIONS}
    for q in QUESTIONS:
        assert len(q['options']) == len(set(q['options'])) == 4
        assert q['answer'] in q['options']
        assert q['explanation'] and q['reference']
    import study_content
    source = open(study_content.__file__).read().lower()
    for name in ('emma', 'michael', 'baylor', 'libfile_', 'file_0000'):
        assert name not in source
    assert all(url.startswith('https://bibleproject.com/videos/') for _, _, url in VIDEOS)


def test_round_is_distinct_and_does_not_mutate_bank():
    import copy
    before = copy.deepcopy(QUESTIONS)
    quiz = make_round(QUESTIONS, 20, random.Random(5))
    assert len(quiz) == len({q['id'] for q in quiz}) == 20
    assert QUESTIONS == before
    assert any(q['options'][0] != q['answer'] for q in quiz)
    assert len(make_round(QUESTIONS[:3], 5)) == 3


def test_grading_and_incomplete_submissions():
    quiz = make_round(QUESTIONS, 5, random.Random(1))
    with pytest.raises(ValueError):
        grade_round(quiz, {})
    answers = {q['id']: q['answer'] for q in quiz}
    assert all(r['correct'] for r in grade_round(quiz, answers))
    answers[quiz[0]['id']] = next(x for x in quiz[0]['options'] if x != quiz[0]['answer'])
    assert sum(r['correct'] for r in grade_round(quiz, answers)) == 4


def test_reset_does_not_touch_other_features():
    state = {'study_answer_q001': 'old', 'public_snapshot_cache': {'keep': True}}
    start_round(SimpleNamespace(session_state=state), QUESTIONS, 5)
    assert 'study_answer_q001' not in state
    assert state['public_snapshot_cache'] == {'keep': True}
    assert state['study_result'] is None


@pytest.mark.parametrize('route', ['study', 'quiz'])
def test_unlisted_route_does_not_fetch_operational_data(monkeypatch, route):
    import streamlit_app
    import study_quiz
    seen = []
    st = SimpleNamespace(set_page_config=lambda **kw: None, query_params={'page': route})
    monkeypatch.setitem(sys.modules, 'streamlit', st)
    monkeypatch.setattr(study_quiz, 'render', lambda obj, page: seen.append(page))
    monkeypatch.setattr(streamlit_app, 'load_public_snapshot', lambda *a, **k: pytest.fail('No feed reads on learning route'))
    streamlit_app.main()
    assert seen == [route]
    assert route not in streamlit_app.PAGES
    assert f'?page={route}' not in (streamlit_app._render_assets() / 'index.html').read_text()


def test_beginner_context_and_exact_download():
    from pathlib import Path
    import hashlib
    from beginner_notes import START_HERE, PAUL_STORY, TERMS, PEOPLE_PLACES, ECS_DETAILS
    assert len(START_HERE) == 5
    assert len(PAUL_STORY) == 6
    assert len(TERMS) >= 15 and len(PEOPLE_PLACES) >= 5 and len(ECS_DETAILS) == 4
    pdf = Path(__file__).with_name('study_files') / 'Understanding_Paul_Galatians_and_First_Corinthians.pdf'
    assert len(pdf.read_bytes()) == 231078
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == '9d7fcaf3170a2d47d73ebc538067e415adccb794e2397f70c7e705a0e7ea1b84'
    assert pdf.read_bytes().startswith(b'%PDF-1.7')
