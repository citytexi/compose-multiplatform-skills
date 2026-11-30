## 📌 Summary (required)
<!-- What changed and why. For a new skill, name its stance in one line. -->


---

## ✅ Checklist (required)
- [ ] Target branch matches the git-flow table (`feature/*`, `bugfix/*` → `develop`; `release/*`, `hotfix/*` → `main`; `chore/back-merge-*` → `develop`)
- [ ] `python3 scripts/check_skill.py --all` passes
- [ ] Library facts and API names verified against official docs; versions pinned with `// verify latest`
- [ ] Every type named in `commonMain` samples exists on every target the skill claims
- [ ] No regression of the upstream corrections listed in `docs/claude/upstream-corrections.md`
- [ ] The skill's stance holds: excluded libraries do not appear as recommendations
- [ ] New skill: added to the README Skills table, removed from the Roadmap, and listed in the `start-default-session` Coverage table
- [ ] Self-review done

---

## 🔗 Related Issue (optional)
<!-- Closes #<n> closes the issue only when the PR merges into develop. -->
Closes #

---

## 📚 Spec and Plan (optional)
<!-- Spec and plan file names under docs/superpowers/ (local only, not in the repo). -->
- Spec:
- Plan:

---

## 💬 Notes for Reviewer (optional)
<!-- Where to focus, open questions, deferred findings and why they were deferred. -->


---

## 🧪 How to Verify (optional)
<!-- Commands to run and what to look for, e.g. the content greps from the plan's acceptance checks. -->
1.
2.
3.
