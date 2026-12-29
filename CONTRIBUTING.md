# Contributing to Asterion

To keep the repository easy to read and maintain, please follow this simple Git commit and development workflow.

---

## Commit Message Style

Write short, direct, natural descriptions of the actual change you just made.

### Examples
```text
Add sample dataset support
Fix dataset loading error
Update dashboard chart layout
Add filters to audit logs
Fix tooltip text visibility
Improve report export handling
Update model evaluation metrics
Add SHAP feature explanations
Fix responsive sidebar layout
Update project setup guide
```

### Guidelines
1. Keep messages short and meaningful (normally 3–7 words).
2. Use ordinary action words: `Add`, `Fix`, `Update`, `Improve`, `Remove`, `Support`.
3. Mention the specific file, component, or feature when helpful.
4. Avoid unnecessary Phase, Task, P0/P1/P2 numbering, marketing language, or long multi-part summaries.
5. Do not force conventional prefixes (`feat(scope):`) when a plain descriptive message is clearer.

### Optional Local Commit Template
Configure Git to load `.gitmessage` automatically:

```bash
git config commit.template .gitmessage
```

---

## Before Every Commit

1. Inspect `git status` and review `git diff`.
2. Group related changes logically (keep unrelated frontend, backend, and ML changes separate when practical).
3. Run the relevant tests:
   - Backend: `cd backend && .\.venv\Scripts\pytest.exe -v`
   - Frontend: `cd frontend && npm test && npm run build`
4. Never commit `.env` files, credentials, tokens, uploaded CSVs, large `.joblib` artifacts, or browser-generated recordings, traces, and temporary QA screenshots.
5. Describe the actual application change in commit messages rather than browser/Playwright tooling unless the change specifically updates test infrastructure.
6. Update `README.md` or `docs/` when behavior or setup changes.
