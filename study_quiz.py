"""Unlisted learning routes, isolated from operational reporting."""
import random
from pathlib import Path

from beginner_notes import START_HERE, PAUL_STORY, TERMS, PEOPLE_PLACES, ECS_DETAILS
from beginner_reasons import SHORT_REASONS

from study_content import QUESTIONS, SECTIONS

VIDEOS = [
    ('The Apostle Paul: Acts 8–12', '5:32', 'https://bibleproject.com/videos/gospel-acts-2/'),
    ('Galatians overview', '9:03', 'https://bibleproject.com/videos/galatians/'),
    ('First Corinthians overview', '8:51', 'https://bibleproject.com/videos/1-corinthians/'),
]


def make_round(pool, count, rng=None):
    """Choose distinct questions and shuffle choices without changing the bank."""
    rng = rng or random.Random()
    selected = rng.sample(pool, min(count, len(pool)))
    return [{**q, 'options': rng.sample(q['options'], len(q['options']))} for q in selected]


def grade_round(questions, answers):
    if any(answers.get(q['id']) not in q['options'] for q in questions):
        raise ValueError('Answer every question before grading.')
    return [{**q, 'selected': answers[q['id']],
             'correct': answers[q['id']] == q['answer']} for q in questions]


def start_round(st, pool, count):
    # Drop only our answer widgets, never dashboard state or another feature.
    for key in list(st.session_state):
        if key.startswith('study_answer_'):
            del st.session_state[key]
    st.session_state['study_round'] = make_round(pool, count)
    st.session_state['study_result'] = None


def render(st, page):
    st.markdown('''<style>.block-container{max-width:1000px!important;padding:2rem 1.2rem!important}
    .stButton button{min-height:44px} h1{letter-spacing:-.03em}</style>''', unsafe_allow_html=True)
    st.title('Scripture study lab')
    st.caption('Galatians 1–6 · First Corinthians 1–15 · ECS 207–215 and 218–228')
    st.caption('Beginner revision · Paul’s story, people, places, and words explained')
    st.markdown('[Study notes](?page=study) · [Practice quiz](?page=quiz) · [Blitzwerk home](?page=home)')
    with st.expander('About this practice tool'):
        st.write('Unlisted, not private: anyone with the link can view it. Original practice questions, not predictions of your quiz. Progress may reset on refresh or navigation, with no score database. The downloadable guide is the exact revised 21-page PDF requested for this site; the web notes explain its context without reproducing textbook pages.')
    if page == 'study':
        render_study(st)
    else:
        render_quiz(st)
    with st.expander('Watch the three selected videos'):
        st.write('BibleProject · 23 minutes 26 seconds total. Videos provide an overview, not extra assigned chapters.')
        for title, duration, url in VIDEOS:
            st.markdown(f'[{title}]({url}) · {duration}')
        st.caption('Keep Acts’ Cornelius episode separate from the Antioch dispute in Galatians. For each letter, connect belonging, freedom, love, and resurrection to its specific community problems.')


def render_study(st):
    st.header('Start with the story, not the vocabulary')
    st.write('Paul is a traveling Jewish teacher writing to communities of Jesus’s followers. First learn who he is and what happened. Then look at the problem each letter answers.')
    pdf = Path(__file__).with_name('study_files') / 'Understanding_Paul_Galatians_and_First_Corinthians.pdf'
    st.download_button('Download the full beginner guide (PDF · 21 pages)',
        data=pdf.read_bytes(), file_name=pdf.name, mime='application/pdf')
    path = st.radio('What would help right now?',
        ['Start here', 'The story of Paul', 'Words, people, and places', 'Chapter-by-chapter notes'],
        key='study_learning_path')
    if path == 'Start here':
        for index, (title, explanation) in enumerate(START_HERE):
            with st.expander(title, expanded=index == 0):
                st.write(explanation)
        st.info('Next: choose The story of Paul above. Read it in order, then try five practice questions. You do not need to memorize every date first.')
    elif path == 'The story of Paul':
        st.caption('Read these steps in order. Dates are approximate textbook estimates, not dates printed in Paul’s letters.')
        for title, explanation in PAUL_STORY:
            st.subheader(title)
            st.write(explanation)
        st.info('The connection: Galatians asks who can belong through Jesus. First Corinthians asks how people who belong together should live.')
    elif path == 'Words, people, and places':
        st.subheader('Words in plain language')
        term = st.selectbox('Choose a word to explain', list(TERMS))
        st.write(TERMS[term])
        st.subheader('Who and where?')
        for title, explanation in PEOPLE_PLACES:
            with st.expander(title):
                st.write(explanation)
    else:
        st.write('Choose the part you are reading. Each note starts with the situation, then explains Paul’s response.')
        category = st.selectbox('Study topic', ['All topics', 'Basics', 'Paul and ECS', 'Galatians', '1 Corinthians'])
        search = st.text_input('Find a word or idea', placeholder='Try: promise, conscience, resurrection').strip().casefold()
        matched = 0
        for group, title, summary in SECTIONS:
            if category != 'All topics' and group != category:
                continue
            if search and search not in f'{title} {summary}'.casefold():
                continue
            matched += 1
            with st.expander(f'{group} · {title}', expanded=bool(search)):
                st.write(summary)
        if not matched:
            st.info('No matching notes. Try a different word or choose All topics.')
        if category in {'All topics', 'Paul and ECS'} and not search:
            st.subheader('More textbook context, when you need it')
            for title, explanation in ECS_DETAILS:
                with st.expander(title):
                    st.write(explanation)
    st.markdown('**Try this:** Explain one idea in your own words, then take a five-question round. If you miss one, read its short reason before retrying.')


def render_quiz(st):
    st.header('Practice, review, repeat')
    st.write('Start with five questions. Read the short explanation after each round, then try again. You do not need to know everything first.')
    st.caption(f'{len(QUESTIONS)} original questions · All assigned chapters and textbook coverage')
    with st.expander('Need a word explained before you start?'):
        term = st.selectbox('Explain a word', list(TERMS), key='quiz_word')
        st.write(TERMS[term])
    categories = ['All topics', 'Basics', 'Paul and ECS', 'Galatians', '1 Corinthians']
    topic = st.selectbox('Question topic', categories, key='study_topic')
    pool = [q for q in QUESTIONS if topic == 'All topics' or q['category'] == topic]
    size = st.selectbox('Round length', [5, 10, 20, 'All available'], key='study_length')
    count = len(pool) if size == 'All available' else min(size, len(pool))
    st.caption(f'{len(pool)} questions available in this topic. Topic and length changes apply to the next round.')
    if st.button('Start new round', type='primary'):
        start_round(st, pool, count)
    questions = st.session_state.get('study_round')
    if not questions:
        st.write('Choose a topic and press Start new round. Five questions is a good first pass.')
        return
    result = st.session_state.get('study_result')
    if result is None:
        with st.form('study_quiz_form'):
            answers = {}
            for index, question in enumerate(questions, 1):
                st.markdown(f'**{index}. {question["prompt"]}**')
                st.caption(question['category'])
                answers[question['id']] = st.radio('Choose one answer', question['options'], index=None,
                    key='study_answer_' + question['id'], label_visibility='collapsed')
            submitted = st.form_submit_button('Check answers', type='primary')
        if submitted:
            try:
                result = grade_round(questions, answers)
            except ValueError as error:
                st.warning(str(error))
                return
            st.session_state['study_result'] = result
            seen = set(st.session_state.get('study_seen', []))
            seen.update(q['id'] for q in questions)
            st.session_state['study_seen'] = sorted(seen)
            st.rerun()
        return
    correct = sum(item['correct'] for item in result)
    st.subheader(f'{correct} / {len(result)} correct · {correct / len(result):.0%}')
    st.progress(correct / len(result))
    st.caption(f'Session coverage: {len(st.session_state.get("study_seen", []))} / {len(QUESTIONS)} unique questions attempted. This is practice, not a predicted exam grade.')
    for index, item in enumerate(result, 1):
        with st.expander(f'{"✓" if item["correct"] else "Review"} {index}. {item["prompt"]}', expanded=not item['correct']):
            st.write('Your answer: ' + item['selected'])
            st.write('Correct answer: ' + item['answer'])
            st.caption(item['reference'])
            st.write('Why: ' + SHORT_REASONS[int(item['id'][1:]) - 1])
            with st.expander('Explain the surrounding topic'):
                st.write(item['explanation'])
    missed = [q for q in result if not q['correct']]
    if missed and st.button(f'Retry missed questions ({len(missed)})'):
        start_round(st, missed, len(missed))
        st.rerun()
    if st.button('Next round'):
        unseen = [q for q in pool if q['id'] not in st.session_state.get('study_seen', [])]
        # Prefer fresh coverage, then fill from previously seen questions.
        if len(unseen) >= count:
            next_pool = unseen
        else:
            used = [q for q in pool if q not in unseen]
            next_pool = unseen + random.sample(used, min(count - len(unseen), len(used)))
        start_round(st, next_pool, count)
        st.rerun()
