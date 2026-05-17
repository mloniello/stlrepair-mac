# GitHub — stlrepair-mac

Repository: **https://github.com/mloniello/stlrepair-mac**

## First-time publish

1. Create an empty repo on GitHub named `stlrepair-mac` (no README/license — this repo already has them).
2. Authenticate: `gh auth login` (or use HTTPS with a personal access token).
3. From the project root:

```bash
git remote add origin https://github.com/mloniello/stlrepair-mac.git
git push -u origin main
```

Or create and push in one step:

```bash
gh repo create mloniello/stlrepair-mac --public --source=. --remote=origin --push
```

## Push updates

```bash
git add .
git commit -m "Your message"
git push origin main
```

## Releases

Build on a Mac, then attach `STL Repair.app` (zipped) to a GitHub Release.

```bash
./scripts/build-mac.sh
cd backend/dist
zip -r STLRepair-mac.zip "STL Repair.app"
```

Upload `STLRepair-mac.zip` to **Releases** on GitHub.
