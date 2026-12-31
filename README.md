# India IPO Board

Open, upcoming, closed and listed IPOs from NSE and BSE, updated around 9 AM and 9 PM IST.

## Setup
1. Create a new public GitHub repo and upload everything here, including the `.github` folder.
2. Settings → Actions → General → Workflow permissions → Read and write.
3. Actions tab → Update IPO data → Run workflow.
4. Settings → Pages → Deploy from a branch → `main`, `/ (root)`.

Your site: `https://<username>.github.io/<repo>/`

## Notes
- These are the unofficial JSON endpoints behind the NSE and BSE websites. They can change or block requests.
- BSE often refuses requests from GitHub's servers, so BSE SME IPOs may be missing.
- GitHub may run scheduled jobs late.
- For information only, not investment advice.
