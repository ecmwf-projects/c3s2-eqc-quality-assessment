# c3s2-eqc-quality-assessment

> [!WARNING]
> Please note that this repository is used for development and review, so quality assessments should be considered work in progress until they are merged into the main branch

> [!NOTE]
> If anything is unclear with the templates, or if you encounter any problems, please report them at [GH164](https://github.com/ecmwf-projects/c3s2-eqc-quality-assessment/issues/164).

## Quick start

Install [uv](https://docs.astral.sh/uv/getting-started/installation/).

To run the quality assurance checks:

```bash
make qa
```

To run them every time you commit:

```bash
make setup
```

To build the book with [Jupyter Book](https://jupyterbook.org) (it needs [Node.js](https://nodejs.org) 18 or later, and offers to install it if it is missing):

```bash
make build-book
```

The site is written to `_pre_build/_build/html`. To preview it locally, start the preview server in a separate terminal:

```bash
make preview-book
```

The site is available at `http://localhost:8000`. The server can keep running while you rebuild the book; refresh your browser to see updates. Stop it with Ctrl+C.

To preview the book while you edit it, run:

```bash
make dev-book
```

It serves the book at the address it prints (usually `http://localhost:3000`) and refreshes the page a few seconds after you save a notebook or page. Restart it after changing `myst.yml` or the scripts. Stop it with Ctrl+C. To check the site exactly as it will be published, use `make build-book` and `make preview-book`.

To install the book dependencies (including `myst-nb`, used for glue) in your own environment:

```bash
pip install --group book  # pip >= 25.1
```

## Naming convention

`{data-type}_{dataset-id}_{assessment-category}_q{question-number}.ipynb`

Data types:

- climate
- insitu
- reanalysis
- satellite
- seasonal
- indicator
- derived
- application

Assessment categories:

- completeness
- consistency
- extremes-detection
- resolution
- timeliness
- uncertainty-quality-flags
- validation

## License

```
Copyright 2023, European Union.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
```
