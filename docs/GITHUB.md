# GitHub — stlrepair-mac

Repository: **https://github.com/mloniello/stlrepair-mac**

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
