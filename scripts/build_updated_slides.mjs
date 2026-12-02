import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { Presentation, PresentationFile } from '@oai/artifact-tool';

const workspaceDir = '/workspace/scratch/ae7a5447f974';
const draftDir = path.join(workspaceDir, '.presentation-draft');
const outputDir = path.join(workspaceDir, 'updated_outputs');
const finalPath = path.join(outputDir, 'CS654_Project4_Final_Presentation_Updated_Phase2.pptx');
const font = 'Liberation Sans';
const W = 1280;
const H = 720;

const C = {
  navy: '#173B67',
  navy2: '#0F2948',
  blue: '#2F73B9',
  orange: '#E87928',
  ink: '#18212B',
  muted: '#536273',
  pale: '#F4F7FA',
  white: '#FFFFFF',
  line: '#D5DEE8',
  green: '#2E8B57',
};

const part1Curve = path.join(workspaceDir, 'upload', 'learning_curves.png');
const part1Compare = path.join(workspaceDir, 'upload', 'configuration_comparison.png');
const phase2Curve = path.join(workspaceDir, 'upload', 'phase2_learning_curves.png');
const phase2Compare = path.join(workspaceDir, 'upload', 'phase2_configuration_comparison.png');

const imageDataUrls = {};
for (const imagePath of [part1Curve, part1Compare, phase2Curve, phase2Compare]) {
  const bytes = await fs.readFile(imagePath);
  imageDataUrls[imagePath] = `data:image/png;base64,${bytes.toString('base64')}`;
}

function textbox(slide, text, x, y, w, h, opts = {}) {
  const shape = slide.shapes.add({
    geometry: 'textbox',
    position: { left: x, top: y, width: w, height: h },
    fill: 'none',
    line: { style: 'solid', fill: 'none', width: 0 },
  });
  shape.text = text;
  shape.text.typeface = font;
  shape.text.fontSize = opts.size ?? 22;
  shape.text.color = opts.color ?? C.ink;
  shape.text.bold = opts.bold ?? false;
  shape.text.italic = opts.italic ?? false;
  return shape;
}

function rect(slide, x, y, w, h, fill, line = 'none') {
  return slide.shapes.add({
    geometry: 'rect',
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: line === 'none' ? { style: 'solid', fill: 'none', width: 0 } : { style: 'solid', fill: line, width: 1 },
  });
}

function title(slide, text, subtitle = '') {
  textbox(slide, text, 64, 42, 1140, 56, { size: 30, bold: true, color: C.navy2 });
  rect(slide, 64, 104, 1152, 3, C.blue);
  if (subtitle) textbox(slide, subtitle, 66, 120, 1140, 30, { size: 14, color: C.muted });
}

function footer(slide, n) {
  textbox(slide, `CS 654 | Project 4    ${n}`, 1030, 684, 180, 20, { size: 10, color: C.muted });
}

function bullets(slide, items, x, y, w, lineH = 32, size = 20, color = C.ink) {
  items.forEach((item, i) => textbox(slide, `—  ${item}`, x, y + i * lineH, w, lineH + 8, { size, color }));
}

function addImage(slide, imagePath, x, y, w, h, alt) {
  slide.images.add({ dataUrl: imageDataUrls[imagePath], alt, fit: 'contain', position: { left: x, top: y, width: w, height: h } });
}

function divider(slide, kicker, heading, detail, n) {
  slide.background.fill = C.navy2;
  rect(slide, 72, 98, 10, 470, C.orange);
  textbox(slide, kicker.toUpperCase(), 118, 146, 950, 40, { size: 18, bold: true, color: '#8FC2F1' });
  textbox(slide, heading, 118, 206, 1000, 120, { size: 48, bold: true, color: C.white });
  textbox(slide, detail, 120, 378, 880, 90, { size: 24, color: '#D9E4F0' });
  textbox(slide, `0${n}`, 1100, 600, 80, 55, { size: 36, bold: true, color: C.orange });
}

function stat(slide, value, label, x, y, w, color = C.navy) {
  rect(slide, x, y, w, 100, C.pale, C.line);
  textbox(slide, value, x + 18, y + 16, w - 36, 40, { size: 30, bold: true, color });
  textbox(slide, label, x + 18, y + 62, w - 36, 28, { size: 14, color: C.muted });
}

function table(slide, headers, rows, x, y, widths, rowH = 42, fontSize = 16) {
  const total = widths.reduce((a, b) => a + b, 0);
  rect(slide, x, y, total, rowH, C.navy);
  let cx = x;
  headers.forEach((h, i) => {
    textbox(slide, h, cx + 10, y + 10, widths[i] - 20, rowH - 12, { size: fontSize, bold: true, color: C.white });
    cx += widths[i];
  });
  rows.forEach((row, r) => {
    const yy = y + rowH * (r + 1);
    rect(slide, x, yy, total, rowH, r % 2 === 0 ? C.white : C.pale, C.line);
    cx = x;
    row.forEach((cell, i) => {
      textbox(slide, String(cell), cx + 10, yy + 10, widths[i] - 20, rowH - 12, { size: fontSize, color: C.ink });
      cx += widths[i];
    });
  });
}

const presentation = Presentation.create({ slideSize: { width: W, height: H } });

// 1. Cover
{
  const s = presentation.slides.add();
  s.background.fill = C.pale;
  rect(s, 0, 0, 1280, 18, C.orange);
  textbox(s, 'CS 654 | PROJECT 4', 74, 78, 700, 32, { size: 18, bold: true, color: C.blue });
  textbox(s, 'Flappy Bird\nReinforcement Learning', 72, 156, 850, 150, { size: 48, bold: true, color: C.navy2 });
  textbox(s, 'From a basic tabular agent to an extended Phase 2 study', 76, 330, 900, 42, { size: 24, color: C.muted });
  rect(s, 76, 420, 520, 4, C.blue);
  textbox(s, 'Part I: basic methods and implementation\nPart II: 20,000-episode training and robust comparisons', 76, 456, 800, 90, { size: 21, color: C.ink });
  textbox(s, 'Brian Porter', 76, 620, 400, 32, { size: 18, color: C.muted });
  footer(s, 1);
}

// 2. Problem and approach
{
  const s = presentation.slides.add();
  s.background.fill = C.white;
  title(s, 'Project question and approach');
  textbox(s, 'How much does the design of the state, reward, and model affect learning in a small Flappy Bird control problem?', 72, 154, 1120, 62, { size: 27, bold: true, color: C.navy2 });
  stat(s, '2', 'actions: flap or do not flap', 72, 270, 240);
  stat(s, 'Q-table', 'transparent baseline', 332, 270, 240);
  stat(s, '3 seeds', 'reported for each method', 592, 270, 240);
  stat(s, '30 eval', 'episodes per seed', 852, 270, 240);
  bullets(s, [
    'Start with a reproducible tabular Q-learning implementation.',
    'Use Part I results to choose targeted Phase 2 extensions.',
    'Compare final policies with the same evaluation protocol.',
  ], 90, 430, 1020, 42, 22);
  footer(s, 2);
}

// 3. Divider Part I
{
  const s = presentation.slides.add();
  divider(s, 'First half of the project', 'Part I — Initial implementation', 'Build the environment, separate the code into modules, and establish a clear baseline.', 3);
}

// 4. Part I methods
{
  const s = presentation.slides.add();
  s.background.fill = C.white;
  title(s, 'Part I: basic methods and implementation');
  textbox(s, 'The first half answered a simple question: can a small, inspectable Q-learning agent learn useful behavior?', 72, 142, 1110, 42, { size: 23, color: C.navy2 });
  table(s, ['Component', 'Part I choice', 'Why it mattered'], [
    ['Environment', 'Flappy Bird with two actions', 'Controlled test problem'],
    ['State', 'Basic vs. expanded discretization', 'Test table size and information'],
    ['Reward', 'Sparse vs. one shaped reward', 'Test intermediate feedback'],
    ['Agent', 'Tabular Q-learning', 'Transparent values and decisions'],
  ], 72, 220, [210, 330, 520], 52, 17);
  textbox(s, 'The code was split into environment, agent, experiment, plotting, and entry-point modules so that training and evaluation could be repeated.', 78, 480, 1080, 70, { size: 21, color: C.ink });
  footer(s, 4);
}

// 5. Part I study and result
{
  const s = presentation.slides.add();
  s.background.fill = C.white;
  title(s, 'Part I: baseline experiment and result');
  textbox(s, '10,000 training episodes per configuration; seeds 0, 1, and 2; 30 greedy evaluation episodes per seed.', 72, 138, 1120, 34, { size: 20, color: C.muted });
  addImage(s, part1Compare, 72, 190, 530, 350, 'Part I configuration comparison');
  table(s, ['Configuration', 'Mean score', 'Best', 'Survival'], [
    ['Sparse + basic', '33.32', '59', '1735.61'],
    ['Sparse + expanded', '7.62', '37', '454.71'],
    ['Shaped + basic', '2.67', '16', '207.80'],
  ], 650, 202, [225, 120, 95, 120], 52, 15);
  textbox(s, 'Result: the sparse basic state was the clear Part I winner. The original expanded state added information but made the table harder to learn within the same budget.', 650, 410, 500, 110, { size: 20, color: C.navy2 });
  footer(s, 5);
}

// 6. Part I lesson
{
  const s = presentation.slides.add();
  s.background.fill = C.white;
  title(s, 'Part I: lessons learned');
  addImage(s, part1Curve, 70, 140, 650, 390, 'Part I learning curves');
  textbox(s, 'The basic sparse-reward agent learned steadily and reached the strongest training average.', 760, 170, 420, 80, { size: 23, bold: true, color: C.navy2 });
  bullets(s, [
    'More state information is not automatically better for a table.',
    'Reward shaping can add a signal without improving the final policy.',
    'The baseline became the reference point for the second half.',
  ], 760, 300, 420, 54, 20);
  rect(s, 760, 510, 410, 75, C.pale, C.line);
  textbox(s, 'Part I decision:\nuse evidence to design a more careful Phase 2.', 780, 526, 370, 50, { size: 19, bold: true, color: C.blue });
  footer(s, 6);
}

// 7. Divider Part II
{
  const s = presentation.slides.add();
  divider(s, 'Second half of the project', 'Part II — Extended Phase 2 study', 'Increase the training budget, refine the state design, add stronger comparisons, and quantify seed variation.', 7);
}

// 8. Phase 2 design
{
  const s = presentation.slides.add();
  s.background.fill = C.white;
  title(s, 'Phase 2: broader methods and stronger evaluation');
  stat(s, '20,000', 'training episodes per method', 72, 142, 250, C.blue);
  stat(s, '6', 'methods compared', 342, 142, 200, C.blue);
  stat(s, '18', 'training runs', 562, 142, 200, C.blue);
  stat(s, '540', 'evaluation episodes', 782, 142, 220, C.blue);
  table(s, ['Method', 'Change from Part I', 'Purpose'], [
    ['Baseline', 'Original sparse + basic state', 'Reference'],
    ['Reduced state', 'Coarser expanded state', 'Control table sparsity'],
    ['Distance shaping', 'Progress signal', 'Test shaped feedback'],
    ['Survival shaping', 'Per-step bonus', 'Test survival pressure'],
    ['Balanced shaping', 'Progress + survival', 'Combine shaping ideas'],
    ['DQN', 'Neural function approximator', 'Model-class baseline'],
  ], 72, 286, [250, 410, 400], 50, 16);
  textbox(s, 'The same standard environment and evaluation protocol were retained so the Phase 2 methods could be compared with the Part I baseline.', 78, 620, 1060, 42, { size: 18, color: C.muted });
  footer(s, 8);
}

// 9. Phase 2 learning curves
{
  const s = presentation.slides.add();
  s.background.fill = C.white;
  title(s, 'Part II: training behavior', '200-episode moving average across all six methods and three seeds');
  addImage(s, phase2Curve, 60, 158, 1160, 492, 'Phase 2 learning curves');
  textbox(s, 'The longer budget let the reduced-state tabular runs pass the original baseline late in training. Shaping stayed lower, while DQN showed much larger seed-to-seed variation.', 78, 655, 1070, 32, { size: 16, color: C.muted });
  footer(s, 9);
}

// 10. Phase 2 results
{
  const s = presentation.slides.add();
  s.background.fill = C.white;
  title(s, 'Phase 2 results: reduced state became the strongest method');
  addImage(s, phase2Compare, 60, 142, 760, 470, 'Phase 2 configuration comparison with 95 percent confidence intervals');
  table(s, ['Method', 'Mean', '95% CI'], [
    ['Reduced state', '38.32', '32.16–44.48'],
    ['Baseline', '31.99', '16.50–47.48'],
    ['Balanced shaping', '16.44', '5.12–27.44'],
    ['Distance shaping', '14.14', '9.77–18.52'],
    ['DQN', '10.50', '-6.92–27.92'],
    ['Survival shaping', '7.10', '3.06–11.14'],
  ], 820, 160, [180, 85, 195], 45, 14);
  textbox(s, 'Main finding: carefully reducing state granularity retained useful pipe information without the full sparsity penalty.', 850, 485, 330, 100, { size: 19, bold: true, color: C.navy2 });
  footer(s, 10);
}

// 11. Direct comparison
{
  const s = presentation.slides.add();
  s.background.fill = C.white;
  title(s, 'What changed from Part I to Part II?');
  table(s, ['Question', 'Part I answer', 'Part II update'], [
    ['Does more state information help?', 'Original expanded state hurt.', 'A coarser reduced state became best.'],
    ['Does reward shaping help?', 'First shaping design was weak.', 'Three shaping variants stayed below sparse tabular methods.'],
    ['Is tabular learning enough?', 'A basic Q-table learned useful behavior.', 'Tabular methods beat the untuned DQN baseline.'],
    ['Is the result stable?', 'Three seeds differed.', 'CIs exposed variation, especially for DQN.'],
  ], 72, 158, [330, 390, 410], 76, 17);
  rect(s, 72, 538, 1140, 88, C.navy2);
  textbox(s, 'Interpretation: method complexity only helped when it matched the available experience and the state representation stayed learnable.', 100, 562, 1080, 50, { size: 24, bold: true, color: C.white });
  footer(s, 11);
}

// 12. Conclusion and demo plan
{
  const s = presentation.slides.add();
  s.background.fill = C.white;
  title(s, 'Conclusion and class demonstration');
  textbox(s, 'The project has two connected but distinct contributions:', 72, 144, 1100, 35, { size: 24, bold: true, color: C.navy2 });
  bullets(s, [
    'Part I established a working environment, modular code, and a transparent sparse-reward baseline.',
    'Part II extended the study to 20,000 episodes, multiple seeds, confidence intervals, shaping variants, reduced discretization, DQN, and robustness checks.',
    'The strongest Phase 2 result was the reduced state at 38.32 mean score; the original baseline remained close at 31.99.',
  ], 90, 208, 1090, 54, 20);
  rect(s, 72, 420, 530, 150, C.pale, C.line);
  textbox(s, 'Demo sequence', 96, 444, 430, 30, { size: 20, bold: true, color: C.blue });
  textbox(s, '1. Show the environment and two actions\n2. Play the best-agent recording\n3. Explain the Part I → Part II result', 96, 486, 460, 74, { size: 18, color: C.ink });
  rect(s, 650, 420, 560, 150, C.navy2);
  textbox(s, 'Takeaway', 678, 444, 480, 30, { size: 20, bold: true, color: '#8FC2F1' });
  textbox(s, 'A smaller, well-chosen state can outperform both a more complex table and an untuned neural baseline.', 678, 486, 500, 68, { size: 21, bold: true, color: C.white });
  footer(s, 12);
}

await fs.mkdir(draftDir, { recursive: true });
await fs.mkdir(outputDir, { recursive: true });
for (const [index, slide] of presentation.slides.items.entries()) {
  const png = await presentation.export({ slide, format: 'png', scale: 1 });
  await fs.writeFile(path.join(draftDir, `slide-${String(index + 1).padStart(2, '0')}.png`), Buffer.from(await png.arrayBuffer()));
}

const candidatePath = path.join(draftDir, 'candidate.pptx');
await (await PresentationFile.exportPptx(presentation)).save(candidatePath);

const skillDir = '/home/agent/.codex/skills/builtins/presentations';
const { finalizePresentation } = await import(pathToFileURL(path.join(skillDir, 'container_tools/artifact_tool_utils.mjs')).href);
const stagingDir = path.join(workspaceDir, '.codex-finalizer');
await fs.mkdir(stagingDir, { recursive: true });
await finalizePresentation({
  workspaceDir,
  candidatePath,
  finalPath,
  pythonExecutable: process.env.CODEX_PRIMARY_RUNTIME_PYTHON,
  integrityValidatorPath: path.join(skillDir, 'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath: path.join(skillDir, 'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs: ['--expected-slide-size-emu', '12192000,6858000', '--validate-bullet-geometry', '--validate-heading-fit'],
  requiredNativeTableOwnerSlides: [],
  fontPolicy: { basis: 'design', families: [font] },
  verifyArtifactToolImport: true,
  receiptPath: path.join(stagingDir, 'CS654_Project4_Final_Presentation_Updated_Phase2.validation.json'),
});

console.log(finalPath);
