# GitHub Publication Commands (Do NOT Run Automatically)

```powershell
# 1. Review current changes
git status
git diff --stat

# 2. Stage permitted files (respects .gitignore — double-check zero data/raw or .env!)
git add -A
git diff --cached --name-only | Select-String -Pattern "data/raw|data/processed|\.env$|duckdb|parquet"

# 3. Create final release commit (after reviewing results)
git commit -m "Release v1.0.0-rc.1: NightOwl Intelligence competition-ready platform"

# 4. Configure private GitHub remote (if not yet added) & push AFTER approval
git remote add origin <YOUR_PRIVATE_GITHUB_REPO_URL>
git push -u origin --all

# 5. Optional tag AFTER approval
git tag -a v1.0.0-rc.1 -m "NightOwl Intelligence release candidate 1"
git push origin v1.0.0-rc.1
```
