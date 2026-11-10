"""Unlisted learning routes, isolated from operational reporting."""
import random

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
    st.markdown('[Study notes](?page=study) · [Practice quiz](?page=quiz) · [Blitzwerk home](?page=home)')
    with st.expander('About this practice tool'):
        st.write('Unlisted, not private: anyone with the link can view it. Original practice questions, not predictions of your quiz. Progress may reset on refresh or navigation, with no score database. Summaries cover the study guide without reproducing textbook pages.')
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
    st.header('Understand the big picture')
    st.write('Galatians asks who belongs to God’s people and how freedom becomes loving responsibility. First Corinthians asks how the cross and resurrection reshape a divided community. ECS adds historical setting, letter form, and careful distinctions between textual evidence and scholarly reconstructions.')
    category = st.selectbox('Study topic', ['All topics', 'Basics', 'Paul and ECS', 'Galatians', '1 Corinthians'])
    search = st.text_input('Find a word or idea', placeholder='Try: promise, conscience, resurrection').strip().casefold()
    matched = 0
    for group, title, summary in SECTIONS:
        if category != 'All topics' and group != category:
            continue
        if search and search not in f'{title} {summary}'.casefold():
            continue
        matched += 1
        with st.expander(title, expanded=bool(search)):
            st.write(summary)
    if not matched:
        st.info('No matching notes. Try a different word or choose All topics.')
    st.markdown('**Quick plan:** Review the big picture, try a five-question round, read every explanation, then retry missed topics. A correct guess is still worth reviewing.')


def render_quiz(st):
    st.header('Practice, review, repeat')
    st.write('Start with five questions. Read the short explanation after each round, then try again. You do not need to know everything first.')
    st.caption(f'{len(QUESTIONS)} original questions · All assigned chapters and textbook coverage')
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

SHORT_REASONS = '''The book name comes first, then chapter, then verse.
Gentile is the term for a person who is not Jewish.
An apostle is sent with a mission or message.
Philemon belongs to the seven letters widely accepted as Paul's own.
Paul's own undisputed letters are the closest direct evidence for his life.
He changed from persecuting Jesus's followers to bringing the message to Gentiles.
These are two names for one person, not two different missionaries.
A dated Roman official provides a historical anchor for Paul's visit.
The letter names Ephesus in 16:8; the guide follows that setting.
The money met material needs and connected Jewish and Gentile communities.
Acts leaves Paul under house arrest. Later traditions discuss his death.
Each letter responds to a real community problem or question.
Ancient readers expected these four broad parts, although Paul could adapt them.
Paraenesis is a technical word for practical moral teaching.
Relief money and preserved correspondence have different purposes.
The Bible contains First and Second Corinthians, although Paul wrote more correspondence.
Parousia names the anticipated return of Jesus.
The regional name had more than one geographical meaning.
The phrase can simply move to a new subject; quotation needs other evidence.
The guide includes the photographed endpoint, not every later chapter.
The missing thanksgiving signals how serious Paul considers the crisis.
Paul argues that Christ, rather than Jerusalem's leaders, originated his mission.
Titus gives Paul a concrete example of Gentile acceptance without circumcision.
Withdrawing from shared meals made Gentile acceptance seem conditional.
The Greek wording permits both readings discussed in the guide.
A later law cannot undo God's earlier promise to Abraham.
The guardian image gives the law a temporary role before Christ.
Paul emphasizes equal belonging and inheritance, not the disappearance of every identity.
Adoption changes the image from restricted status to family membership and inheritance.
Paul uses their story to illustrate the freedom of the promise.
Freedom is for helping others, not ignoring responsibility.
Self-control is one of the listed character qualities produced by the Spirit.
Good character and different abilities for service are related but distinct ideas.
Gentleness and awareness of one's own vulnerability shape restoration.
Helping someone and expecting responsible conduct can happen together.
Paul's final emphasis is what Christ's cross creates, rather than outward status.
Chloe's people bring news of the church's arguments.
Cephas is another name for Peter.
A crucified Messiah challenges pride in wealth, wisdom, and powerful leaders.
Paul means a divine purpose that people did not previously understand.
The following verse stresses revelation through the Spirit, not only future mystery.
Teachers contribute different work, but God produces the growth.
This passage describes the church together; chapter 6 applies temple language to bodies.
Their competitive loyalties contradict their claim to spiritual maturity.
A steward manages what belongs to another and must do so faithfully.
Timothy reinforces Paul's teaching and example rather than inventing a rival message.
A small amount of yeast spreads; Paul uses this to explain a communal problem.
Paul distinguishes internal accountability from judging everyone outside the church.
Having a right does not prove that using it is helpful or freeing.
The passage concerns destructive disputes within the community, not concealing harm.
Paul values singleness but explicitly says marriage is not sinful.
Paul describes mutual responsibilities rather than one-sided control.
Someone may copy an action while believing it wrong, damaging conscience.
Correct knowledge should strengthen people, not inflate the knowledgeable person's status.
Giving up a genuine right can help others receive the gospel.
Adapting to an audience does not remove moral responsibility to Christ.
Shared religious experiences did not prevent the wilderness generation's failures.
Paul separates worship participation from an ordinary meal or purchase.
Unequal treatment contradicts a shared meal centered on Christ's self-giving.
Any reading of the silence passage must also reckon with women speaking in chapter 11.
Gifts serve others rather than establish a ranking of human worth.
Like different body parts, members contribute different necessary functions.
Love is the bridge between the description of gifts and rules for using them.
Without love, even spectacular abilities fail their purpose.
Other people must understand speech for it to encourage and strengthen them.
The guide presents competing explanations and does not pretend the debate is settled.
Paul ties believers' future resurrection directly to Christ's resurrection.
The first part of a harvest points toward the harvest still to come.
The body is changed from mortality, not simply thrown away.
The brief reference does not explain the practice fully or instruct readers to adopt it.
Paul's Jewish identity coexisted with Greek language and cultural influences.
The Damascus experience precedes the Corinth ministry, letters, and later persecution.
The reconstruction tries to explain missing correspondence; it is not an extra surviving book.
The opening textbook discussion connects the letter with persecution and Timothy's news.
The textbook offers possible explanations, not proof that all occurred.
These are the combined photographed printed-page ranges used by the guide.
Recognition by other leaders differs from being the original source of a calling.
Paul appeals to their experience before any requirement for Torah observance.
Waiting for each other directly counters the unequal meal practices.
Resurrection defeats death, which Paul names as the last enemy.
'''.strip().splitlines()
