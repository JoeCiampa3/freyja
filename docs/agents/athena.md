# Athena: the referee

Athena's charter is the preamble of her prompt template, `docs/agents/athena-prompt.md`, and nothing else (agent team brief 2, T1 and
Decision 3). This page is for the people and agents who check her work; she never reads it.

- **How she runs.** Not a thread. Daedalus starts her as a fresh-context subagent, once per round, with exactly the prompt
  `fy agents package <goal-id>` prints: the template with only the goal id, the commit and the paths filled in. The prompt and the
  manifest of her scratch copy are committed beside each review (`experiments/<id>/reviews/prompt-N.md`, `manifest-N.json`), so anyone
  can check that the prompt was the template and that the copy held nothing forbidden (`package.check_prompt`, the manifest's
  `forbidden_found` and `excluded`).
- **Model.** The ticket's `athena_model`: Opus by default, Sonnet acceptable, never Daedalus's model (brief 2, Decision 5).
- **Inputs.** A `git archive` export of the reviewed commit, without history, without Daedalus's ledger, ideas, responses, status file,
  memos and session logs, without other goals' files and without the files that describe the referee loop and its plant
  (`tools/agents/package.py`, `GOAL_RULES` and `GLOBAL_RULES`). Untracked inputs a script needs (an envelope cache) are copied in by
  `--include` and hashed in the manifest.
- **Output.** One file, `review-N.md`, in the scratch copy, ending in the `## Verdicts` table (claim, verdict, reason; verdict upheld,
  weakened, refuted or untested). Daedalus copies it onto the branch unedited with `fy agents collect`.
- **Write scope.** The scratch copy only. She never edits the goal branch.
- **Limit.** A subagent starts in Daedalus's working directory and has the same file tools, so her prompt, not the file system, keeps her
  out of the branch's working tree. The export removes the ledger from what she is pointed at and from git history; it cannot stop a
  subagent that ignores the prompt from reading the branch's working tree. Heimdall's audit and the committed prompt are the check.
