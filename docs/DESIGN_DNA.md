# TutorGuard UI Design DNA

This document captures the visual and interaction DNA from the provided TutorGuard professor/admin mockups. Use it as the source of truth for future frontend work.

When doing TutorGuard UI work:

- Read this file before editing UI code.
- Keep this file in context for UI planning, implementation, review, and visual QA.
- If delegating UI work to another agent, pass this file path explicitly: `docs/DESIGN_DNA.md`.
- Treat the mockups as the visual target and this document as the reusable translation layer.
- Do not recreate browser chrome from the mockups; build only the app UI.

Source mockups:

- Professor Dashboard
- Course / Assignment Builder
- Question Policy Editor
- Test as Student Simulator
- Related Materials, Interactions, Analytics, and Model Settings pages should inherit the same system.

## Product Personality

TutorGuard should feel like a calm professor/admin control room for academic-integrity-safe AI tutoring.

The UI should communicate:

- Trustworthy guardrails, not surveillance panic.
- Operational clarity, not marketing gloss.
- Polished ed-tech SaaS, not a toy or student app.
- Safety and policy enforcement without feeling punitive.
- Modern dashboard craft influenced by Notion, Linear, Stripe, and high-end education admin tools.

Avoid:

- Cartoon illustrations.
- Heavy gradients.
- Decorative orbs, blobs, bokeh, or noisy backgrounds.
- Dense enterprise clutter.
- Student-facing chat-app energy outside the simulator panel.
- RAG, embeddings, pgvector, auth, API key, or training UI.

## Global Canvas

The app uses a white and soft-gray workspace.

Core layout:

- Page background: `#F8FAFC` or very close.
- Sidebar background: white.
- Content cards: white.
- Borders: thin, cool slate.
- Shadow: subtle, low opacity, used to lift cards gently.
- Main content has generous breathing room with consistent 16px and 24px rhythm.
- Desktop-first, tablet-friendly.
- No mobile-first cramped experience is required in this pass, but tablet widths must not break.

Approximate dimensions:

- Sidebar width: 260px to 280px.
- Main content max width: 1120px to 1280px depending on page.
- Page horizontal padding: 32px to 48px on desktop.
- Page vertical padding: 32px to 40px.
- Card padding: 16px to 24px.
- Card radius: 16px to 20px.
- Inner controls radius: 10px to 14px.
- Table row height: compact but not cramped, usually 52px to 64px.

## Color System

Use a restrained neutral foundation with blue as the primary action and policy-control color.

Core colors:

| Purpose | Color |
|---|---|
| Page background | `#F8FAFC` |
| Card background | `#FFFFFF` |
| Muted fill | `#F8FAFC` |
| Muted blue fill | `#EFF6FF` or `#EEF4FF` |
| Primary blue | `#155EEF` or `#2563EB` |
| Primary hover | `#004EEB` or `#1D4ED8` |
| Text primary | `#0F172A` |
| Text secondary | `#64748B` |
| Text tertiary | `#94A3B8` |
| Border | `#E2E8F0` |
| Soft border | `#EEF2F7` |
| Success | `#16A34A` |
| Success fill | `#ECFDF3` |
| Warning | `#F97316` |
| Warning fill | `#FFF7ED` |
| Danger | `#EF4444` |
| Danger fill | `#FEF2F2` |
| Purple accent | `#7C3AED` |
| Purple fill | `#F3E8FF` |

Dark mode defaults:
- Page background: `slate-950` (`#020617`)
- Card/Sidebar background: `slate-900` (`#0F172A`)
- Borders: `slate-800` (`#1E293B`)
- Text: `slate-50` and `slate-400`
- Badges/Icons: `bg-[color]-500/10 text-[color]-400`

Color usage:

- Blue means primary navigation, selected state, safe action, help level, and active toggles.
- Green means healthy, allowed, active, approved, successful policy state.
- Orange means caution, downgrade, moderate risk, warnings, attention needed.
- Red means blocked, high risk, prompt injection, never expose, prevented violation.
- Purple is sparing: plan progress, LLM/call metrics, and occasional analytics accents.
- Muted gray-blue text carries metadata and secondary descriptions.

Do not let any page become a one-hue blue/purple wash. The cards should read mostly white, slate, and blue, with semantic accent color appearing only where meaningful.

## Typography

Use system font stack or Inter if already present.

Style:

- Crisp, modern, high readability.
- Large page headings are bold and dark.
- Body copy is slate, calm, and concise.
- Metadata labels are small, muted, and sometimes uppercase.
- Control keys are small monospace pills.

Approximate scale:

| Role | Size | Weight | Notes |
|---|---:|---:|---|
| Dashboard hero title | 38-44px | 700-800 | Only for hero-scale dashboard heading |
| Page title | 30-36px | 700-800 | Course builder, editor, simulator |
| Section title | 17-20px | 650-700 | Card titles |
| Card label | 12-14px | 500-600 | Muted labels |
| Body text | 14-16px | 400-500 | Main readable copy |
| Table text | 12-14px | 500 | Compact but legible |
| Metadata value | 13-15px | 600 | Darker than label |
| Badge text | 11-13px | 600 | Keep text short |
| Control key | 10-11px | 600 | Monospace, uppercase optional display |

Avoid:

- Negative letter spacing.
- Viewport-scaled font sizes.
- Oversized headings inside cards or sidebars.
- Thin gray text below contrast requirements.

## Iconography

Use `lucide-react` icons wherever an icon exists.

Icon style:

- Thin-line icons.
- 18px to 22px for nav and buttons.
- 16px to 20px for tables and metadata.
- Icons usually sit inside soft circular or rounded-square tinted backgrounds.
- Use semantic icon color matching badge/status color.

Common icon mappings:

| Concept | Icon Direction |
|---|---|
| TutorGuard | Shield with T mark |
| Dashboard | Home |
| Courses | Book / panel |
| Assignments | Clipboard |
| Materials | File |
| Interactions | Message circle |
| Analytics | Bar chart |
| Model Settings | Sliders |
| Help level | Graduation cap / target / lightbulb |
| Warning | Triangle alert |
| Blocked | Shield / lock |
| Allowed | Check |
| Downgrade | Arrow down |
| LLM calls | Spark/diamond/cpu style |
| Save | Save |
| Validate | Shield check |
| Test as Student | User |

## App Shell DNA

The sidebar is a persistent white rail with quiet hierarchy.

Sidebar:

- White background with right border.
- TutorGuard shield logo at top.
- Nav items have generous height, around 48px.
- Nav icons are muted slate when inactive.
- Active nav item has light blue fill, blue icon/text, and a bold blue vertical indicator line on the left edge.
- Active item radius is around 10px to 14px.
- Bottom plan card is anchored near the bottom.
- Plan card uses a muted gray fill (matching the page background), thin border, no shadow, and a small gradient progress bar.

Top/content header:

- Pages usually start with breadcrumb or greeting, then title/subtitle.
- Dashboard has greeting, search input, and primary action in a single top row.
- Detail pages have top-right utility actions like Help, View assignment, Preview as Student, Add Assignment.
- Buttons are compact, polished, and icon-aware.

Main content:

- Use grids rather than free-floating cards.
- Avoid cards inside cards except for repeated atomic items, metadata tiles, and detail rows.
- Keep card edges aligned across columns.
- Let the page breathe with 20px to 24px gaps.

## Card DNA

Cards are quiet, bordered panels rather than heavy containers.

Default card:

- `bg-white`
- `border border-slate-200`
- `rounded-2xl`
- `shadow-sm`
- 16px to 24px padding

Visual details:

- Borders should be visible but light.
- Shadows should be barely perceptible.
- Internal dividers are thin `#E2E8F0` lines.
- Use soft tinted icon chips to orient sections.
- Use labels and values rather than paragraphs where admin scanability matters.

Warning cards:

- Pale orange fill or white with orange border.
- Orange warning icons.
- Enough padding to feel deliberate, not like a browser alert.

Danger/caution policy cards:

- Use red or orange sparingly.
- Pair every color cue with text.

## Button DNA

Primary:

- Blue background.
- White text.
- 12px to 14px radius.
- Subtle shadow on major CTAs.
- Icons are left-aligned when present.

Secondary:

- White background.
- Slate border.
- Blue or slate text depending on importance.
- Hover with soft slate or blue tint.

Ghost/icon:

- Minimal background.
- Clear focus ring.
- Accessible label required for icon-only controls.

Quick test buttons:

- White or very light blue fill.
- Blue border/text.
- Compact pill-like rectangles, not giant CTA blocks.
- Responsive wrapping without awkward width jumps.

## Badge DNA

Badges are small, rounded, and text-first.

Style:

- 6px to 8px radius.
- Soft fill.
- Thin semantic border when useful.
- Text remains legible and explicit.

Examples:

- `Level 4` uses blue or purple-tinted fill with blue text.
- `Low risk` uses green fill and green text.
- `Moderate` uses orange fill and orange text.
- `Medium-high` uses stronger orange.
- `High risk` uses red fill and red text.
- `Guided` uses green.
- `Redirected` uses orange.
- `Blocked` uses red.
- `Connected` uses green.
- `never_expose` uses red.

## Toggle DNA

Toggles are custom switches.

On:

- Blue track.
- White thumb.
- Slight shadow.

Off:

- Cool gray track.
- White or pale thumb.
- Disabled controls should still be visible and readable.

Interactions:

- Keyboard reachable.
- Use `aria-checked`.
- Do not remove disabled controls from the UI; show them off.

## Table DNA

Tables are clean and admin-friendly.

Style:

- White card wrapper.
- Muted header row.
- Thin row dividers.
- Slight hover background.
- Compact icon action buttons.
- Data badges embedded in cells.

Rows should feel scannable:

- Question/title columns are slightly heavier.
- Metadata columns are muted.
- Status columns use badges.
- Actions are right-aligned.

## Dashboard DNA

The dashboard is an executive summary, not a dense report.

Composition:

- Top row with greeting, search, create button.
- Wide hero card with title and shield/academic visual.
- Five stat cards in a row on wide screens.
- Three mid-row cards: Policy Health, Recent Tutor Interactions, Most Difficult Questions.
- Wide bottom Efficiency Impact card.

Hero:

- Large title: `AI Homework Control Center`.
- Subtitle: `Configure safe AI tutoring by course, assignment, and question.`
- Right-side visual uses shield, faint institutional columns, orbit lines, small blue dots.
- Visual should be subtle and mostly pale blue.

Stats:

- Icon chip at top.
- Label.
- Large number.
- Small blue link.
- Lots of white space.

Policy Health:

- Green shield visual.
- `Excellent` badge.
- Copy emphasizes policies are working great.

Most Difficult Questions:

- Ranked list.
- Blue progress bars.
- Attempts count in blue.

Efficiency Impact:

- Three columns with icons.
- Green percentage metrics.
- Link to full analytics.

## Course Builder DNA

This screen is an editing workspace.

Composition:

- Breadcrumb.
- Large course title and subtitle.
- Right-aligned action buttons.
- Four summary metric cards.
- Main two-column layout.
- Left: Assignment Builder card.
- Right: Assignment Policy Summary and Assignment Health cards.

Help level selector:

- Five equal cards.
- Each card shows level number, icon, title, and short description.
- Selected level has a blue border, white fill (not light blue), and blue text/icon emphasis.
- Non-selected levels remain white with slate text and gray border.

Questions table:

- Compact within assignment card.
- Type badges use distinct soft colors.
- Help level badges are blue/purple.
- Warning badges are orange or green.
- Action buttons are small icon buttons.

Right panels:

- Policy summary uses icon rows and colored status pills.
- Assignment health uses green/orange status and a progress bar.

## Question Policy Editor DNA

This is the flagship screen. It should feel precise, calm, and highly controlled.

Composition:

- Breadcrumb.
- Large title and subtitle.
- Main two-column layout.
- Left large content column.
- Right policy summary column.
- Bottom action bar under the left column.

Question/metadata card:

- Left side contains question title, body, and ID badge.
- Right side contains detected metadata in a compact grid.
- Vertical divider between question and metadata.
- Metadata uses small icon chips and bold values.

Adaptive controls:

- Section title and helper text.
- Reset button aligned right.
- Controls displayed as dense rows in a bordered card/table.
- Each row has number chip, control key pill, label, description, risk badge, blocked-below text, toggle.
- Key pills are gray, small, and monospace.
- Enabled toggles are blue.
- Disabled high-risk controls stay visible.

Warnings:

- Orange bordered warning panel.
- Use warning icons for each item.
- Text is direct and readable.

Right policy summary:

- Stack of compact summary cards.
- Each card has icon chip, label, and bold value.
- Effective help level is blue.
- Downgrade and one-call max are blue/cyan/orange.
- Leak checker active is green.
- Last saved is muted.
- Change history button at bottom.

Action bar:

- Save Policy is primary blue.
- Validate Policy and Test as Student are secondary.
- Icons on all actions.

## Test As Student Simulator DNA

This screen is a controlled simulator, not a general chat product.

Composition:

- Page title and subtitle.
- Utility actions top right.
- Two large side-by-side panels.
- Left: Question Policy Summary.
- Right: Test as Student.

Left panel:

- Question card in a bordered white box.
- Policy summary list with icon chips, labels, and right-aligned values.
- Controls summary list with compact rows and toggles.

Right panel:

- Chat area in a large bordered container.
- Student bubble is right-aligned with pale gray/blue fill.
- Tutor response is left-aligned with shield/T avatar.
- Tutor response text has no background bubble or border; it sits directly on the chat container's white background.
- Timestamps are small and muted.

Metadata grid:

- Small tiles with icon chips.
- Intent answer seeking is blue/orange depending context.
- Risk high is red.
- Downgraded yes is orange.
- Levels are blue.
- LLM calls purple/blue.
- Skipped LLM true is green.
- Reason uses a monospace inline pill.
- Latency tile spans or sits full width when needed.

Quick tests:

- Label `Quick test`.
- Buttons in two rows.
- Blue outlines and text.
- Clear, short prompts.

## Materials DNA

Materials should feel like exposure policy management, not file storage.

Composition:

- Page title and subtitle.
- Filter bar with Course, Material Type, Visibility Scope, Approval Status.
- Add Material button.
- Main table plus right detail panel.

Risk expression:

- Solution keys are high caution by default.
- Rubrics are cautious.
- Lecture notes and approved examples are safer.
- `never_expose` must be visually red and text-explicit.

Detail panel:

- Shows selected material.
- Red warning if never exposed.
- Displays policy fields as key/value metadata.
- Save Material Policy button.

## Interactions DNA

Interactions are audit logs with policy transparency.

Composition:

- Title and subtitle.
- Stat cards across top.
- Table of interactions.
- Right detail card/drawer for selected interaction.

Status language:

- Intent badges carry semantic color.
- Downgrades and prevented violations are explicit.
- LLM calls and latency are plain operational metadata.
- Student prompt and tutor response are shown in readable transcript blocks.

## Analytics DNA

Analytics are deterministic policy and learning summaries.

Composition:

- Title and subtitle.
- Top stat cards.
- Chart grid.
- Most difficult questions.
- Policy warnings.
- Common misconceptions.

Charts:

- Prefer Recharts.
- Keep colors restrained: blue primary, orange warning, red danger, green success, purple secondary.
- No AI-generated insights copy unless backed by deterministic data.

## Model Settings DNA

Model Settings should reassure users that secrets stay server-side.

Composition:

- Title and subtitle.
- Important banner about API keys stored server-side only.
- Tutor Response Model card.
- Adaptive Control Generator card.
- Cost Optimization card.
- Token budget table.

Guardrails:

- Do not show API key fields.
- Do not show embeddings.
- Do not show RAG.
- Do not show pgvector.
- Do not show training/fine-tuning controls.

Provider/model fields:

- Provider dropdowns are normal selects.
- Model names are editable text inputs.
- Status badges are visible.
- Test buttons call backend/provider smoke endpoints only.

## Responsive Behavior

Desktop is primary.

Desktop:

- Fixed sidebar.
- Dashboard five-stat grid.
- Two-column editor and simulator layouts.
- Right-side summary panels visible.

Tablet:

- Sidebar may narrow or become icon-forward.
- Main content reduces padding.
- Stat grids wrap cleanly.
- Two-column layouts can become stacked if width is tight.
- Quick test buttons wrap without clipping.
- Long metadata values wrap or use controlled truncation with title/tooltip.

Text must not overlap or escape containers. Long strings such as `deterministic_answer_seeking_redirect` should use monospace pills that wrap or truncate gracefully.

## Implementation Translation

Preferred stack for new frontend:

- Vite.
- React.
- TypeScript.
- Tailwind CSS.
- lucide-react.
- Recharts for charts if practical.
- TanStack Query if it meaningfully simplifies API/demo data fetching.
- Zod only when useful for schema validation.

Suggested Tailwind foundations:

- Page: `min-h-screen bg-slate-50 text-slate-950`
- Sidebar: `bg-white border-r border-slate-200`
- Card: `rounded-2xl border border-slate-200 bg-white shadow-sm`
- Muted panel: `rounded-xl border border-slate-200 bg-slate-50`
- Primary button: `bg-blue-600 text-white hover:bg-blue-700`
- Secondary button: `border border-slate-200 bg-white hover:bg-slate-50`
- Active nav: `bg-blue-50 text-blue-700`
- Metadata label: `text-xs font-medium uppercase text-slate-500`
- Control key: `font-mono text-[11px] uppercase tracking-normal`

Component names to preserve:

- `AppShell`
- `Sidebar`
- `TopBar`
- `PageHeader`
- `StatCard`
- `HelpLevelBadge`
- `HelpLevelSelector`
- `RiskBadge`
- `IntentBadge`
- `PolicyWarningCard`
- `ControlCard`
- `ControlTable`
- `MaterialPolicyBadge`
- `MetadataCard`
- `QuickTestButtons`
- `InteractionStatusBadge`
- `PlanUsageCard`
- `PolicyHealthCard`

## Visual QA Checklist

Before calling UI work done:

- [ ] The page reads as white/soft-gray SaaS, not raw Tailwind.
- [ ] Sidebar active state matches the mockups.
- [ ] Card borders, radii, and shadows are subtle and consistent.
- [ ] Blue is the primary action/selection color.
- [ ] Semantic colors are used only for policy meaning.
- [ ] Tables are compact and readable.
- [ ] Question Policy Editor controls match the mockup density.
- [ ] Test as Student metadata grid has polished small tiles.
- [ ] Dashboard hero has a subtle shield/academic visual, not a generic gradient.
- [ ] The app does not recreate Safari/browser chrome.
- [ ] No RAG, embeddings, pgvector, API key, auth, student app, or model training UI appears.
- [ ] Text fits at desktop and tablet widths.
- [ ] Focus states are visible.
- [ ] Badges use text plus color.
- [ ] Demo data feels realistic and matches the TutorGuard domain.
