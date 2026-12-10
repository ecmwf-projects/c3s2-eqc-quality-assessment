PRE_BUILD_DIR := _pre_build
PRE_BUILD_FLAGS := "--no-disclaimer"
UNWANTED_DIR := __MACOSX

# Keep the tooling out of .venv, which may hold a notebook development environment
export UV_PROJECT_ENVIRONMENT ?= .venv-tools


.PHONY: help setup qa qa-all clean-book pre-build-book patch-jupyter-book build-book test-book-urls preview-book dev-book

.DEFAULT_GOAL := help

help: ## Show this help menu
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-16s\033[0m %s\n", $$1, $$2}'

setup: ## Install the git hooks, so the checks run when you commit
	uv run pre-commit install

qa: ## Run code quality tools
	uv run pre-commit run --all-files
	uv run pre-commit run --hook-stage manual --from-ref origin/main --to-ref HEAD

qa-all: ## Run code quality tools on all files
	uv run pre-commit run --all-files --hook-stage manual

clean-book: ## Remove temporary build directory
	rm -fr $(PRE_BUILD_DIR)

pre-build-book: clean-book ## Prepare temporary files and run pre-build script
	tmpdir=$$(mktemp -d) && cp -r * "$$tmpdir" && rm -fr "$$tmpdir/$(UNWANTED_DIR)" && mv "$$tmpdir" $(PRE_BUILD_DIR)
	uv run --group book python scripts/pre-build.py $(PRE_BUILD_DIR) $(PRE_BUILD_FLAGS)

patch-jupyter-book: # Use the full file names in page URLs
	uv run --group book python scripts/patch-jupyter-book.py

build-book: pre-build-book patch-jupyter-book ## Build the Jupyter Book
	cd $(PRE_BUILD_DIR) && uv run --project $(CURDIR) --group book jupyter-book build --html --strict
	uv run python scripts/post-build.py $(PRE_BUILD_DIR)/_build/html

test-book-urls: patch-jupyter-book ## Check that pages get the full file name as URL
	uv run --group book python scripts/test-book-urls.py

preview-book: ## Serve the built book at http://localhost:8000 (Ctrl+C to stop)
	uv run python -m http.server 8000 --bind 127.0.0.1 --directory $(PRE_BUILD_DIR)/_build/html

dev-book: pre-build-book patch-jupyter-book ## Preview the book with live reload while you edit it (Ctrl+C to stop)
	uv run --group book python scripts/dev-book.py . $(PRE_BUILD_DIR) $(PRE_BUILD_FLAGS)
