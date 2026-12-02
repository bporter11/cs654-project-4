from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports' / 'final' / 'CS654_Project4_Final_Report_Updated_Phase2.docx'
P1_CURVES = ROOT / 'upload' / 'learning_curves.png'
P1_CONFIG = ROOT / 'upload' / 'configuration_comparison.png'
P2_CURVES = ROOT / 'upload' / 'phase2_learning_curves.png'
P2_CONFIG = ROOT / 'upload' / 'phase2_configuration_comparison.png'

BLACK = '000000'
NAVY = '17365D'
BLUE = '2F75B5'
GRAY = '666666'
LIGHT_GRAY = 'D9E1F2'
PALE_BLUE = 'F3F7FB'


def set_font(run, size=10.5, bold=False, color=BLACK, italic=False):
    name = 'Liberation Sans'
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rpr.rFonts.set(qn('w:ascii'), name)
    rpr.rFonts.set(qn('w:hAnsi'), name)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = RGBColor.from_string(color)


def add_text(paragraph, text, **kwargs):
    run = paragraph.add_run(text)
    set_font(run, **kwargs)
    return run


def shade(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = tcpr.find(qn('w:shd'))
    if shd is None:
        shd = OxmlElement('w:shd')
        tcpr.append(shd)
    shd.set(qn('w:fill'), fill)


def cell_margins(cell, top=100, start=110, bottom=100, end=110):
    tcpr = cell._tc.get_or_add_tcPr()
    tcmar = tcpr.first_child_found_in('w:tcMar')
    if tcmar is None:
        tcmar = OxmlElement('w:tcMar')
        tcpr.append(tcmar)
    for key, value in [('top', top), ('start', start), ('bottom', bottom), ('end', end)]:
        node = tcmar.find(qn(f'w:{key}'))
        if node is None:
            node = OxmlElement(f'w:{key}')
            tcmar.append(node)
        node.set(qn('w:w'), str(value))
        node.set(qn('w:type'), 'dxa')


def cell_borders(cell):
    tcpr = cell._tc.get_or_add_tcPr()
    borders = tcpr.first_child_found_in('w:tcBorders')
    if borders is None:
        borders = OxmlElement('w:tcBorders')
        tcpr.append(borders)
    for edge in ('top', 'left', 'bottom', 'right'):
        node = borders.find(qn(f'w:{edge}'))
        if node is None:
            node = OxmlElement(f'w:{edge}')
            borders.append(node)
        node.set(qn('w:val'), 'single')
        node.set(qn('w:sz'), '6')
        node.set(qn('w:color'), LIGHT_GRAY)


def repeat_header(row):
    trpr = row._tr.get_or_add_trPr()
    marker = OxmlElement('w:tblHeader')
    marker.set(qn('w:val'), 'true')
    trpr.append(marker)


def add_heading(doc, text, level=1):
    p = doc.add_paragraph(style=f'Heading {level}')
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(7 if level == 1 else 4)
    p.paragraph_format.space_after = Pt(5)
    add_text(p, text, size=16 if level == 1 else 13, bold=True)
    return p


def add_body(doc, text, space_after=6):
    p = doc.add_paragraph(style='Body Text')
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.08
    add_text(p, text)
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.space_after = Pt(3)
    add_text(p, text)
    return p


def add_label_paragraph(doc, label, text):
    p = doc.add_paragraph(style='Body Text')
    p.paragraph_format.space_after = Pt(6)
    add_text(p, label, size=10.5, bold=True, color=NAVY)
    add_text(p, text)
    return p


def add_caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(8)
    add_text(p, text, size=9.2, italic=True, color=GRAY)


def add_figure(doc, path, caption, width=6.35):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run()
    inline = run.add_picture(str(path), width=Inches(width))
    inline._inline.docPr.set('descr', caption)
    inline._inline.docPr.set('title', caption)
    add_caption(doc, caption)


def add_table(doc, headers, rows, widths, font_size=8.8):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    header = table.rows[0]
    repeat_header(header)
    for i, value in enumerate(headers):
        cell = header.cells[i]
        cell.text = ''
        cell.width = Inches(widths[i])
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        shade(cell, NAVY)
        cell_margins(cell, top=110, bottom=110)
        cell_borders(cell)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        add_text(p, str(value), size=font_size, bold=True, color='FFFFFF')
    for row_index, row in enumerate(rows):
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cell = cells[i]
            cell.text = ''
            cell.width = Inches(widths[i])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            shade(cell, 'FFFFFF' if row_index % 2 == 0 else PALE_BLUE)
            cell_margins(cell, top=90, bottom=90)
            cell_borders(cell)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            add_text(p, str(value), size=font_size)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return table


def add_page_number(paragraph):
    run = paragraph.add_run()
    begin = OxmlElement('w:fldChar')
    begin.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = ' PAGE '
    end = OxmlElement('w:fldChar')
    end.set(qn('w:fldCharType'), 'end')
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(end)
    set_font(run, size=9, color=GRAY)


def page_break(doc):
    doc.add_page_break()


doc = Document()
section = doc.sections[0]
section.top_margin = Inches(0.75)
section.bottom_margin = Inches(0.7)
section.left_margin = Inches(0.82)
section.right_margin = Inches(0.82)
section.header_distance = Inches(0.3)
section.footer_distance = Inches(0.3)

for style_name, size in [('Normal', 10.5), ('Body Text', 10.5), ('Title', 28), ('Heading 1', 16), ('Heading 2', 13)]:
    style = doc.styles[style_name]
    style.font.name = 'Liberation Sans'
    style._element.rPr.rFonts.set(qn('w:ascii'), 'Liberation Sans')
    style._element.rPr.rFonts.set(qn('w:hAnsi'), 'Liberation Sans')
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor.from_string(BLACK)
    if style_name in ('Title', 'Heading 1', 'Heading 2'):
        style.font.bold = True

header = section.header.paragraphs[0]
header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
add_text(header, 'CS 654  |  Project 4', size=9, color=GRAY)
footer = section.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_text(footer, 'Flappy Bird Reinforcement Learning   |   ', size=9, color=GRAY)
add_page_number(footer)

# Cover
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Inches(1.25)
add_text(p, 'CS 654 Project 4', size=18, bold=True, color=BLUE)
p = doc.add_paragraph(style='Title')
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(18)
p.paragraph_format.space_after = Pt(14)
add_text(p, 'Flappy Bird Reinforcement Learning', size=28, bold=True)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_text(p, 'Final Project Report Updated With Phase 2', size=18, color=GRAY)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(36)
add_text(p, 'Student: Brian Porter\n', size=12)
add_text(p, 'Part I: initial tabular implementation and basic comparisons\n', size=12)
add_text(p, 'Part II: extended 20,000 episode training and robust methods', size=12)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.left_indent = Inches(0.8)
p.paragraph_format.right_indent = Inches(0.8)
p.paragraph_format.space_before = Inches(0.7)
add_text(p, 'This report separates the first half of the project from the second half so that the original baseline work and the later extensions can be evaluated on their own terms.', size=12, color=NAVY)
page_break(doc)

# Executive summary
add_heading(doc, 'Executive Summary', 1)
add_body(doc, 'This project studies how state representation, reward design, and model type affect a reinforcement learning agent in Flappy Bird. The agent chooses whether to flap while observing the bird and nearby pipes. The project began with a transparent tabular Q-learning implementation. It then expanded into a larger Phase 2 study with coarser state discretization, several reward shaping functions, a DQN baseline, multiple seeds, confidence intervals, and environment robustness checks.')
add_label_paragraph(doc, 'Part I finding. ', 'In the initial 10,000-episode study, sparse reward with the basic state was the strongest of the three original configurations. It averaged 33.32 pipes passed, compared with 7.62 for the sparse expanded state and 2.67 for the shaped basic state.')
add_label_paragraph(doc, 'Part II finding. ', 'After 20,000 episodes per method, the reduced expanded-state configuration had the highest mean score at 38.32 across three seeds. The original baseline averaged 31.99. The DQN baseline averaged 10.50, while the reward shaping variants ranged from 7.10 to 16.44.')
add_body(doc, 'The results show why the project was divided into two stages. The first stage established a working environment, a reproducible Q-learning pipeline, and a clear baseline. The second stage tested whether the baseline could be improved or challenged by changing the state representation, reward function, model class, and evaluation scope.')
add_heading(doc, 'Project contributions', 2)
for item in [
    'Built a modular Flappy Bird environment and tabular Q-learning agent.',
    'Compared the original basic state, expanded state, and shaped reward designs.',
    'Added a reduced expanded state to decrease table sparsity.',
    'Added distance, survival, and balanced reward shaping variants.',
    'Added an optional neural DQN baseline using the same environment.',
    'Ran 20,000 training episodes per Phase 2 method with three seeds and 30 evaluation episodes per seed.',
    'Generated reproducible tables, confidence intervals, learning curves, comparison charts, and demonstration videos.',
]:
    add_bullet(doc, item)
page_break(doc)

# Part I divider
add_heading(doc, 'Part I  Initial Project And Basic Methods', 1)
add_body(doc, 'The first half of the project focused on making the problem work end to end. The team built the environment, separated the code into modules, implemented tabular Q-learning, and compared a small number of state and reward choices. This stage answered the basic question: can a simple, inspectable agent learn useful Flappy Bird behavior?')
add_heading(doc, '1 Problem And Motivation', 1)
add_body(doc, 'Flappy Bird is simple to describe but difficult to control reliably. The bird must stay within the vertical space between pipes while the environment moves forward. A flap changes the bird velocity, and a poor decision can end the episode quickly. This makes the environment useful for studying timing, delayed consequences, and the effect of state design.')
add_body(doc, 'The project used Q-learning because the table makes the learned values easy to inspect. A neural network can approximate values for many states, but it is harder to show exactly what the agent learned. Starting with a table also made it possible to focus on the reinforcement learning design choices before adding a more complex model.')
add_heading(doc, '2 Basic Implementation', 1)
add_body(doc, 'The environment exposes two actions: flap and do not flap. It returns numerical observations describing the bird and the nearby pipes. The environment records score, pipes passed, survival steps, and episode termination. The code was divided into environment, agent, experiment, plotting, and entry-point modules so that training and evaluation were repeatable.')
add_heading(doc, 'Basic state and expanded state', 2)
add_body(doc, 'The basic state discretizes the most important information for the next decision: bird position, bird velocity, distance to the next pipe, and relative gap position. The expanded state adds information about the following pipe. This extra information may be useful in principle, but it also creates more state combinations for a tabular agent to learn.')
add_heading(doc, 'Sparse and shaped rewards', 2)
add_body(doc, 'The sparse reward gives meaningful feedback when the bird passes a pipe and when it crashes. The shaped reward adds an intermediate signal based on how the bird is positioned relative to the pipe gap. The shaping signal was treated as an experiment rather than an assumption because extra feedback can help or can steer the agent toward short-term behavior that does not maximize the final score.')
page_break(doc)

# Part I experiment and results
add_heading(doc, '3 Part I Experimental Design', 1)
add_body(doc, 'The first final study trained three configurations for 10,000 episodes each. Every configuration used seeds 0, 1, and 2. After training, each seed was evaluated for 30 episodes using the same greedy evaluation procedure. The evaluation metrics were average score, best score, median score, standard deviation, survival steps, pipes passed, and training time.')
add_table(doc, ['Configuration', 'Reward', 'State', 'Purpose'], [
    ['Sparse + basic', 'Sparse', 'Basic', 'Reference configuration'],
    ['Sparse + expanded', 'Sparse', 'Expanded', 'Test additional pipe information'],
    ['Shaped + basic', 'Shaped', 'Basic', 'Test intermediate guidance'],
], [2.0, 1.0, 1.0, 2.75], 9.2)
add_heading(doc, '4 Part I Results', 1)
add_table(doc, ['Configuration', 'Avg score', 'Best', 'Median', 'Std dev', 'Survival', 'Train time'], [
    ['Sparse + basic', '33.32', '59', '32.77', '2.85', '1735.61', '257.25 s'],
    ['Sparse + expanded', '7.62', '37', '6.77', '1.48', '454.71', '62.87 s'],
    ['Shaped + basic', '2.67', '16', '2.70', '0.10', '207.80', '44.50 s'],
], [1.65, .75, .55, .75, .7, 1.0, 1.0], 8.5)
add_body(doc, 'The sparse basic-state configuration was the clear Part I winner. It survived longer and passed more pipes than the alternatives. The expanded state had more information but performed worse, which suggested that the larger table was harder to learn within the available budget. The shaped reward was the weakest of the three in this implementation.')
add_figure(doc, P1_CURVES, 'Figure 1. Part I learning curves from the original 10,000-episode comparison.', 6.35)
add_figure(doc, P1_CONFIG, 'Figure 2. Part I configuration comparison.', 6.35)
page_break(doc)

add_heading(doc, '5 What Part I Established', 1)
add_body(doc, 'The first half established a working baseline and identified two design risks. First, adding state variables can make a table sparse. Second, reward shaping is not automatically helpful. These results gave the project a concrete direction for the second half: test whether a smaller expanded state could keep useful information without the full sparsity penalty, compare several shaping functions instead of one, and measure the tradeoff against a neural baseline.')
add_heading(doc, 'Transition to Part II', 2)
add_body(doc, 'Part I answered whether a basic tabular agent could learn the task. Part II asked a more demanding question: how does the best simple approach compare with carefully chosen extensions when all methods receive a larger training budget and the same evaluation protocol?')
add_bullet(doc, 'The original sparse basic agent became the reference baseline for Phase 2.')
add_bullet(doc, 'The expanded state was redesigned into a coarser reduced state rather than discarded completely.')
add_bullet(doc, 'Reward shaping was separated into multiple functions so that one shaping choice would not stand in for all shaping methods.')
add_bullet(doc, 'DQN was added as a function-approximation baseline.')
add_bullet(doc, 'The evaluation runner added confidence intervals and changed-environment tests.')
page_break(doc)

# Part II divider
add_heading(doc, 'Part II  Extended Phase 2 Study', 1)
add_body(doc, 'The second half expanded the project from a three-configuration tabular comparison into a broader study of robustness and representation. The same environment family and evaluation logic were retained so that the new results could be compared with the Part I baseline.')
add_heading(doc, '6 Phase 2 Experimental Design', 1)
add_body(doc, 'Each Phase 2 method was trained for 20,000 episodes using seeds 0, 1, and 2. Each trained policy was evaluated for 30 episodes. The aggregate score in the table below is the mean of the three seed-level evaluation means. The reported 95% confidence interval is computed across those three seed-level means, so it reflects variation across training seeds rather than treating every evaluation episode as independent.')
add_table(doc, ['Phase 2 method', 'Training', 'Seeds', 'Evaluation'], [
    ['Every method', '20,000 episodes', '0, 1, 2', '30 episodes per seed'],
    ['Total records', '6 methods', '18 runs', '540 evaluation episodes'],
], [2.15, 1.5, 1.0, 2.0], 9.0)
add_heading(doc, 'Methods included', 2)
add_bullet(doc, 'Baseline: sparse reward with the original basic state.')
add_bullet(doc, 'Reduced state: sparse reward with a coarser expanded state intended to reduce table sparsity.')
add_bullet(doc, 'Distance shaping: adds a progress signal based on distance from the pipe gap.')
add_bullet(doc, 'Survival shaping: adds a small per-step survival bonus.')
add_bullet(doc, 'Balanced shaping: combines distance progress and a small survival bonus.')
add_bullet(doc, 'DQN: a neural function approximator trained on the same numerical observations and action space.')
add_heading(doc, 'Robustness checks', 2)
add_body(doc, 'The Phase 2 runner also evaluated the baseline policy under changed environment parameters, including a narrower gap, wider pipe spacing, and stronger gravity. These tests were kept separate from the main comparison because they measure generalization rather than standard-environment performance.')
page_break(doc)

# Phase 2 results
add_heading(doc, '7 Phase 2 Results', 1)
add_body(doc, 'The extended training changed the ranking of the two sparse tabular state designs. The reduced expanded state became the strongest configuration at 38.32 average score, while the original baseline averaged 31.99. The reward shaping variants remained below both sparse tabular methods. DQN completed the training runs, but its mean score was lower and its seed variation was much larger.')
add_table(doc, ['Method', 'Mean score', '95% CI low', '95% CI high', 'Seeds'], [
    ['Baseline', '31.99', '16.50', '47.48', '3'],
    ['Reduced state', '38.32', '32.16', '44.48', '3'],
    ['Distance shaping', '14.14', '9.77', '18.52', '3'],
    ['Survival shaping', '7.10', '3.06', '11.14', '3'],
    ['Balanced shaping', '16.44', '5.12', '27.44', '3'],
    ['DQN', '10.50', '-6.92', '27.92', '3'],
], [1.85, 1.0, 1.0, 1.0, .65], 8.8)
add_figure(doc, P2_CONFIG, 'Figure 3. Phase 2 configuration comparison with 95% confidence intervals.', 5.25)
add_heading(doc, 'Interpretation', 2)
add_label_paragraph(doc, 'Reduced state. ', 'The coarser expanded representation performed best after the longer training budget. This suggests that the extra pipe information may be useful when the discretization is controlled well enough to avoid making the table too sparse.')
add_label_paragraph(doc, 'Original baseline. ', 'The basic sparse-reward state remained strong and had a mean score close to the reduced-state result. It is still the simplest and most transparent method, which makes it a useful choice for demonstration even though it was not the numerical winner in Phase 2.')
add_label_paragraph(doc, 'Reward shaping. ', 'The shaping functions did not match the sparse tabular methods. The balanced version performed better than the survival-only version, but neither reached the baseline or reduced-state means. This supports the Part I conclusion that reward shaping needs careful calibration.')
add_label_paragraph(doc, 'DQN. ', 'The DQN result shows that adding a neural network did not automatically improve this small problem. The negative lower confidence bound reflects high seed variation, not a negative score. The result should be treated as a baseline for future tuning rather than proof that DQN cannot solve the task.')

# Phase 2 curves
add_heading(doc, '8 Phase 2 Training Behavior', 1)
add_body(doc, 'The Phase 2 curves show the 200-episode moving average over the full 20,000-episode training budget. The chart includes all three seeds for each method. It is intentionally more detailed than the Part I chart because the purpose of Phase 2 was to study how methods behave across a longer run and across random initializations.')
add_figure(doc, P2_CURVES, 'Figure 4. Phase 2 learning curves for all six methods and three seeds.', 6.35)
add_body(doc, 'The curves show that the extended budget allowed several tabular configurations to improve well beyond their early training behavior. The reduced-state runs eventually reached the highest training averages in the chart, which is consistent with their highest Phase 2 evaluation mean. The reward shaping curves generally remained lower. DQN showed more variable learning behavior across seeds, which matches its wide confidence interval.')
add_body(doc, 'Training curves alone do not determine the final ranking. The report uses the separate evaluation episodes to measure the final policy, while the curves are used to understand learning speed, late-stage stability, and differences between seeds.')
add_heading(doc, 'Part I versus Part II', 2)
add_table(doc, ['Question', 'Part I answer', 'Part II update'], [
    ['Does more state information help?', 'The original expanded state hurt performance.', 'A coarser reduced state became the top Phase 2 method.'],
    ['Does reward shaping help?', 'The first shaping design performed poorly.', 'Three shaping variants remained below sparse tabular methods.'],
    ['Is tabular learning enough?', 'A basic Q-table learned useful behavior.', 'The tabular methods still outperformed the untuned DQN baseline.'],
    ['Is the result stable?', 'Three seeds showed clear differences.', 'Confidence intervals exposed seed variation, especially for DQN.'],
], [1.65, 2.25, 2.6], 8.5)
page_break(doc)

# Discussion and demo
add_heading(doc, '9 Discussion And Limitations', 1)
add_heading(doc, 'What changed after extended training', 2)
add_body(doc, 'The Part I expanded state was too detailed for the original tabular learner and budget. Phase 2 did not simply increase training time. It also changed the discretization so that the expanded state used fewer, wider bins. This distinction matters because the Phase 2 result suggests that the problem was not necessarily the idea of using more pipe information. The problem was the combination of fine state detail and limited visits to each table entry.')
add_body(doc, 'The extended results also show that reward shaping and neural approximation are design choices, not guaranteed improvements. The sparse reward already gives a clear task signal, and the tabular learner can exploit it effectively when the state is manageable. The DQN baseline may need learning-rate, replay, target-update, and exploration tuning before it can be judged as a mature competitor.')
add_heading(doc, 'Limitations', 2)
for item in [
    'The Phase 2 confidence intervals use three seeds, so they are useful indicators of variation but not a final statistical study.',
    'The DQN implementation was included as a baseline and was not tuned as extensively as the tabular methods.',
    'The environment remains small and synthetic compared with a real control problem.',
    'The robustness checks change selected environment parameters but do not cover every possible difficulty setting.',
    'Training time depends on the cluster and should be compared only within the same execution setup.',
]:
    add_bullet(doc, item)
add_heading(doc, '10 Presentation And Demonstration Plan', 1)
add_body(doc, 'The presentation should make the two halves of the project explicit. Begin with the problem and the basic tabular implementation. Show the Part I result that motivated more careful state and reward experiments. Then introduce Phase 2 as a deliberate extension rather than mixing all methods together from the beginning.')
for item in [
    'Show the environment and explain the two actions.',
    'Use the Part I chart to establish the original baseline and the failure of the first expanded and shaped designs.',
    'Introduce the Phase 2 changes: reduced state, three shaping functions, DQN, longer training, multiple seeds, and robustness checks.',
    'Show the Phase 2 comparison chart and explain the confidence intervals.',
    'Play the best-agent recording and connect the visible behavior to the evaluation score and survival steps.',
    'Close with the main lesson: a smaller, well-chosen state can outperform both a more complex table and an untuned neural baseline.',
]:
    add_bullet(doc, item)
page_break(doc)

add_heading(doc, '11 Conclusion', 1)
add_body(doc, 'The project developed from a basic tabular Q-learning implementation into a broader experimental study. Part I showed that a compact sparse-reward agent could learn useful Flappy Bird behavior and provided a reproducible baseline. Part II extended the study to 20,000 episodes per method, three seeds, confidence intervals, alternative discretization, several reward shaping functions, DQN, and changed-environment tests.')
add_body(doc, 'The final Phase 2 result favored the reduced expanded state, which averaged 38.32 compared with 31.99 for the original baseline. The reward shaping variants and DQN baseline scored lower in this study. The strongest conclusion is therefore about matching method complexity to the amount and type of available experience. Extra state detail can help when discretized carefully, while extra reward terms or a neural model can add complexity without improving the final policy.')
add_body(doc, 'The report and presentation should treat the first half and second half as connected but distinct contributions. The first half established correctness and a transparent baseline. The second half tested robustness and broader methods. Together, they show both how the agent was built and how the team used evidence to refine the project.')
add_heading(doc, 'References', 1)
for ref in [
    '[1] R. S. Sutton and A. G. Barto, Reinforcement Learning: An Introduction, 2nd ed. MIT Press, 2018.',
    '[2] C. J. C. H. Watkins and P. Dayan, “Q-learning,” Machine Learning, vol. 8, pp. 279–292, 1992.',
    '[3] R. S. Sutton, “Learning to predict by the methods of temporal differences,” Machine Learning, vol. 3, pp. 9–44, 1988.',
    '[4] V. Mnih et al., “Human-level control through deep reinforcement learning,” Nature, vol. 518, pp. 529–533, 2015.',
    '[5] Farama Foundation, Gymnasium documentation, accessed for environment and evaluation conventions.',
]:
    p = doc.add_paragraph(style='Body Text')
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.first_line_indent = Inches(-0.25)
    p.paragraph_format.space_after = Pt(5)
    add_text(p, ref, size=10)

doc.core_properties.title = 'Flappy Bird Reinforcement Learning Final Project Report Updated With Phase 2'
doc.core_properties.subject = 'CS 654 Project 4 final report'
doc.core_properties.author = 'Brian Porter'
doc.core_properties.keywords = 'reinforcement learning, Q-learning, DQN, Flappy Bird, CS 654'
doc.save(OUT)
print(OUT)
