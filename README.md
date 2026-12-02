# Aula 9 (part 1) — Continuous Integration with GitHub Actions
### Luís Gomes · MESW0023 · 2 Dec 2026

Set up Continuous Integration (CI) with GitHub Actions: enforce a test-coverage threshold, run a data
pipeline in CI, and switch from a GitHub-hosted to a self-hosted runner.

This is the first of two labs today. Keep an eye on the time: the monitoring lab follows.

To get credit for this lab, demonstrate your work to me during the class.

## Deliverables
- [ ] **Deliverable 1:** Open a pull request that shows one failing check (coverage below the threshold)
  and then a passing one (coverage above it). Show me the PR with the red and the green check, and point
  out in the logs where coverage made the job pass or fail. Be ready to discuss when enforcing coverage is
  actually useful.
- [ ] **Deliverable 2:** Run the pipeline as part of CI and show me the logs where its summary is printed.
  Explain what CI adds compared to running the script on your own machine.
- [ ] **Deliverable 3:** Make the workflow run on your self-hosted runner. Trigger a run and show me in
  the logs that it ran on your machine. Explain the difference between a GitHub-hosted and a self-hosted
  runner, and when you'd prefer each.

## What's in this repository
- `ticket_pipeline.py`: a small data pipeline for ticket orders, using only the Python standard library.
  It loads `orders.csv`, validates every order, drops the invalid ones and prints tickets sold and revenue
  per event. It exits with code 1 when more than 20% of the orders are invalid.
- `orders.csv`: 40 sample orders, 4 of them deliberately broken.
- `tests/test_ticket_pipeline.py`: the tests, two of them still to complete.
- `.github/workflows/ci.yml`: the CI workflow.

## Step 0: Repository setup

### Create your repository
1. Open this repository on GitHub and click **Use this template → Create a new repository**.
2. Name it `aula09-ci-<your-first-name>` under your own account.
3. **Set the visibility to Private.**

> Private matters once you add a self-hosted runner (Step 4): on a public repository, anyone could open a
> pull request that runs their code on your machine.

### Local setup
```bash
git clone https://github.com/<your-username>/aula09-ci-<your-first-name>.git
cd aula09-ci-<your-first-name>
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Run the pipeline and the tests locally
```bash
python ticket_pipeline.py orders.csv
python -m pytest -q --cov=ticket_pipeline --cov-report=term-missing
```
The `Missing` column lists the lines no test runs. Keep it in mind for Step 2.

## Step 1: Read the workflow
Open `.github/workflows/ci.yml` and identify:
- **`on`:** the events that trigger the workflow (a push to `main`, a pull request into `main`);
- **`jobs` / `runs-on`:** the job and the machine it runs on (`ubuntu-latest` is a fresh VM from GitHub);
- **`steps`:** what runs, in order. `uses:` runs a published action, `run:` runs a shell command.

The "Run tests with coverage" step runs the same command as you did locally, plus `--cov-fail-under=50`:
- coverage ≥ 50% → pytest exits with 0 → the step and the job pass (green check);
- coverage < 50% → pytest exits with non-zero → the job fails (red cross).

Push anything to `main` and open the **Actions** tab to watch the first run.

## Step 2: Raise the coverage threshold (Deliverable 1)
1. Create a branch, change the threshold in `ci.yml` to **70**, push and open a pull request into `main`.
   The check fails: the tests cover about 62% of `ticket_pipeline.py`.
2. Complete the `TODO`s in `tests/test_ticket_pipeline.py`, and add tests for the lines that are still
   missing (hint: nothing tests `main` yet).
3. Push to the same branch. The pull request runs CI again and the check turns green once coverage
   reaches 70%.

> A coverage gate stops coverage from silently dropping, but 100% coverage doesn't mean the code is
> correct: a test without assertions also "covers" lines. Look at what `TODO(1)` to `TODO(4)` ask you
> to assert.

## Step 3: Run the pipeline in CI (Deliverable 2)
Complete the `TODO` at the end of `ci.yml` with a step that runs `ticket_pipeline.py` on `orders.csv`, so
the CI logs show the summary. Push, open the run and find the output.

Then break the data on a branch (e.g. set the quantity of a few orders to `0`) and push: the pipeline
exits with 1 and the job fails. This is a data-validation gate: bad data can't reach `main` unnoticed.

> In the group project, CI should run fast checks: tests, linting, data validation, building the Docker
> images. Long jobs (big data processing, load tests) usually run outside CI, because every push would
> wait for them and pay for them.

## Step 4: Self-hosted runner (Deliverable 3)
So far every run happened on a VM from GitHub. Now run the workflow on your own machine.

### Install the runner
1. In your repository, go to **Settings → Actions → Runners → New self-hosted runner**.
2. Pick your OS and follow the commands shown: download the runner, configure it with the token
   (`./config.sh ...`, press Enter to accept the defaults), and start it with `./run.sh`
   (Windows: `run.cmd`). Leave that terminal open.

### Use it in the workflow
1. Change `runs-on: ubuntu-latest` to `runs-on: self-hosted`.
2. Your machine already has Python, so replace the "Set up Python" step with:
   ```yaml
   - name: Show Python
     run: python3 --version
   ```
   You need Python 3.11 or newer installed. On Windows, use `python` instead of `python3`.
3. Push. The terminal running the runner prints the job, and the logs show your machine's name as the
   runner.

When you're done, stop the runner (Ctrl+C) and remove it under **Settings → Actions → Runners**.

## Troubleshooting
- **Coverage too low:** run `python -m pytest --cov=ticket_pipeline --cov-report=term-missing` and look
  at the `Missing` column.
- **`ModuleNotFoundError: ticket_pipeline` in the tests:** run pytest from the repository root, as
  `python -m pytest` (not plain `pytest`).
- **The job stays "Queued":** the self-hosted runner isn't running (`./run.sh`), or `runs-on` doesn't
  match its labels.
- **`pip: command not found` on the self-hosted runner:** use `python3 -m pip install -r requirements.txt`
  in the install step.

## Additional resources
- [GitHub Actions documentation](https://docs.github.com/en/actions)
- [Workflow syntax reference](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)
- [pytest-cov documentation](https://pytest-cov.readthedocs.io/)
- [About self-hosted runners](https://docs.github.com/en/actions/hosting-your-own-runners)
- [Protected branches (require checks to pass before merging)](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches)

---
Adapted from the [MLIP GitHub Actions lab](https://github.com/BhuvanashreeM/lab6-github-actions-template)
(Carnegie Mellon University, Machine Learning in Production).
