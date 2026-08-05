# ai-skills

A collection of Agent **skills** — self-contained packages of instructions and tooling that teach an Agent how to do a specific kind of task well.

Each skill lives in its own top-level directory and is fully independent, so this repo can grow to hold many skills side by side. A skill is just a folder with a `SKILL.md` (YAML frontmatter + instructions) plus any scripts, assets, and templates it needs.

## Skills

| Skill | What it does |
|---|---|
| [`html-presentation`](./html-presentation) | Build a single, fully self-contained reveal.js slide deck as one offline `.html` file — no build tools, no network, no external dependencies. |

## Layout

```
ai-skills/
├── README.md
└── <skill-name>/
    ├── SKILL.md        # required: frontmatter (name, description) + instructions
    ├── scripts/        # executable helpers the skill calls
    ├── assets/         # bundled files used in output (templates, libraries, fonts)
    ├── templates/      # starting-point files the user/Claude fills in
    └── examples/       # worked examples
```

## Adding a skill

Create a new top-level directory and give it a `SKILL.md`. Claude's [`skill-creator`](https://code.claude.com/docs) workflow is a good way to draft, test, and refine one, but this repo is not limited to Claude only. Keep each skill's assets inside its own directory so skills stay independent and portable.
