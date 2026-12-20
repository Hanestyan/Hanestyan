# Setup & Customization Guide

## 1. Repository Name

Create a public GitHub repository named exactly `<your-username>/<your-username>` (for example, `Hanestyan/Hanestyan`) and push these files to the `main` branch.

## 2. Customize Your Profile Content

Edit `data/profile.json`:
- `username`: Your GitHub username.
- `name.first` & `name.last`: Displayed in the Hero card.
- `tagline`, `location`, `website`: Your short bio, location, and main link.
- `categories`: Language filters and descriptions for the 3 monochrome category cards.
- `featured_projects`: Up to 3 featured projects under *What I'm building*.

Replace `assets/portrait.txt` with your own ASCII art portrait (recommended max 22 lines, ~45 characters wide).

## 3. Run Locally

```bash
pip install -r scripts/requirements.txt
python -m unittest discover -s scripts -p "test_*.py"
python scripts/render.py
```

If `GITHUB_TOKEN` is set in your environment, `profile_stats.py` fetches live contribution data via GitHub GraphQL API. Without a token, it fetches public repo counts via REST API and uses a deterministic preview heatmap.

## 4. Enable Daily Automation

GitHub Actions is configured in `.github/workflows/update-profile.yml` to run daily at `00:00 UTC` and on manual dispatch:
1. Ensure **Settings → Actions → General → Workflow permissions** is set to **Read and write permissions**.
2. *(Optional)* To include private contributions in your stats, create a Personal Access Token (`read:user`), add it as a repository secret named `PROFILE_TOKEN`, and update `GITHUB_TOKEN` in `.github/workflows/update-profile.yml` to `${{ secrets.PROFILE_TOKEN }}`.
