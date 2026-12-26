# Sift

A daily job search that reads thousands of posts and shows the few worth your time.

**[Try the demo](https://sift-job-search.vercel.app)** · [Case study](https://nkatsitadze.vercel.app/projects/sift)

Most "remote" jobs are open to a handful of countries, and many posts don't say so until the last line. Sift collects posts every morning, removes the obvious mismatches with plain rules, asks an AI model to judge the rest, and **checks the model's answers in code** before anyone sees them. It runs on free plans.

This is the public version. The real one is private, because it holds someone's job search. All jobs, companies and people here are invented.

## How it works

```mermaid
flowchart LR
  A[Job boards, Telegram channels,<br>companies' own job pages] --> B[Merge duplicates]
  B --> C[Rules: role, age,<br>country, office]
  C --> D[Open the job page:<br>still open? since when?]
  D --> E[Gemini judges fit<br>and quotes the location]
  E --> F[Code checks the quote<br>and the country]
  F --> G[(Postgres)]
  G --> H[Website: save, apply,<br>hide with a reason]
```

- **The model never has the last word on location.** It must copy the exact words that say who can apply. Code checks that the words are in the post, and that they really include the person's country. If not, the job goes to "Check location".
- **Nothing disappears silently.** A doubtful job is shown with the reason. If the AI fails or its free limit is reached, jobs are shown as "not scored".
- **A job is sent once**, also when several sites post it, or a site re-lists it with a new date.
- **Rules are tested against labelled posts**, so a change that would lose a good job fails the tests.

## What is here

| Folder | |
|---|---|
| [`web/`](web) | The website: Next.js, React, TypeScript, Tailwind CSS. Same screens as the real one; the database is replaced by the visitor's browser |
| [`search/`](search) | The search: Python, Gemini, 235 tests |
| [`database/`](database) | Postgres tables and access rules (Supabase). Each person can read only their own jobs. For reading; the demo doesn't use them |

## Run it

```
cd web && npm install && npm run dev        # the demo on http://localhost:3000
npm test && npm run e2e                     # unit tests, then a real browser (npx playwright install chromium first)

cd search && uv run pytest                  # no network, no keys
```

## Good manners

Sites that refuse automated readers, in robots.txt or in their terms, are left out. Text from sites that forbid AI use is never sent to the model, and pages are opened one at a time.
