# Skills Hub

The local Skills Hub ships with ten registered business workflow skills: product launch planner, SEO metadata draft, freelance proposal outline, pricing/break-even calculator, 7-day content planner, backup health review, product validation checklist, competitor snapshot brief, client onboarding checklist and customer support reply draft.

## Security model
Only handlers registered in \`modules/skills.py\` can run. Skill inputs are JSON objects with size limits. The app does not download or execute arbitrary skill code, shell commands, macros or external agents. Skill output is a draft/result and requires user review. Enable/disable state and run history are stored in SQLite and audited.

## Add a future skill
1. Add a short skill definition under \`skills/<skill-id>/SKILL.md\`.
2. Implement a pure or narrowly scoped Python handler in \`modules/skills.py\`.
3. Register the handler in \`SKILLS\` and \`HANDLERS\`.
4. Add validation, unit tests and an explicit API action if needed.
5. Keep external messaging, publishing, account access, spending and payments outside autonomous skill execution.
