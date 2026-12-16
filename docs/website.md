# Updating the Publications page

The [website](https://github.com/truthmakersemantics/truthmakersemantics.github.io)
builds the publication list and PDF together from this repository's `main`
branch. Each deployment replaces the [PDF](https://truthmakersemantics.github.io/publications/tms-bibliography.pdf)
at the same address. The build creates no releases or tags.

## Manual rebuild

Open [Build and deploy](https://github.com/truthmakersemantics/truthmakersemantics.github.io/actions/workflows/build-and-deploy.yaml)
in the website repository and select **Run workflow** on `main`. This works
without a cross-repository token. For the initial Pages configuration, see
the [website deployment guide](https://github.com/truthmakersemantics/truthmakersemantics.github.io/blob/main/docs/deployment.md).

## Automatic rebuilds

The [bibliography workflow](../.github/workflows/publications.yml) requests
a website build on each push to `main`. GitHub scopes the default workflow
token to this repository, so the request needs a token with permission to
[run the website workflow](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event).

1. Make sure `build-and-deploy.yaml` is on the website's `main` branch.
2. Create a fine-grained personal access token. Select `truthmakersemantics`
   as the resource owner, grant access only to `truthmakersemantics.github.io`,
   and set **Actions** to **Read and write** under repository permissions.
3. In **tms-bibliography**, open [Settings → Secrets and variables → Actions](https://github.com/truthmakersemantics/tms-bibliography/settings/secrets/actions).
   Create a repository secret named `WEBSITE_ACTIONS_TOKEN` and paste the token
   as its value.
4. To test without making a commit, run [Rebuild the publications site](https://github.com/truthmakersemantics/tms-bibliography/actions/workflows/publications.yml)
   on `main`. Check the job log for warnings, then confirm that a new run
   appears under [Build and deploy](https://github.com/truthmakersemantics/truthmakersemantics.github.io/actions/workflows/build-and-deploy.yaml)
   in the website repository.

The bibliography job only sends the request. Follow the build and deployment
in the website repository. If the secret is missing, the bibliography job
issues a warning and skips the request.

## Website data

Run `make web` in a full Git checkout with the [build tools](build.md).
The export uses [data/tms.bib](../data/tms.bib) and
[data/keywords.csv](../data/keywords.csv). The [legacy snapshot](../data/bib/README.md)
remains available for older links.

Pandoc parses names and identifiers. Biber preserves title capitalization
and article numbers. The export groups aliases under their preferred keywords
for filtering and keeps the labels as written in each entry.

The date added is the first commit date for each key, taking recorded
[key changes](../data/citation-key-renames.csv) into account. Recent additions
are the works added on the most recent such date. An uncommitted new work
has no addition date yet.
