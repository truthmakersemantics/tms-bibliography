DATA_DIR    = data
DIST_DIR    = dist
BUILD_DIR   = build
PDF_BUILD   = $(BUILD_DIR)/pdf
PLOT_BUILD  = $(BUILD_DIR)/analysis

PYTHON      ?= python3
BIBER       ?= biber
BIBTEX      ?= bibtex
PDFLATEX    ?= pdflatex
PANDOC      ?= pandoc
CURL        ?= curl

BIB_FILE    = $(DATA_DIR)/tms.bib
BIB_EXPORT  = $(DIST_DIR)/tms.bib
YAML_FILE   = $(DIST_DIR)/tms.yaml
JSON_FILE   = $(DIST_DIR)/tms.json
WEB_FILE    = $(DIST_DIR)/publications.json
STATS_FILE  = $(PLOT_BUILD)/statistics.tex
KEYWORD_MAP = $(PDF_BUILD)/keywords.tex
FREQ_PLOT   = $(DIST_DIR)/figures/tms-frequency.pdf
PDF_FILE    = $(DIST_DIR)/tms-bibliography.pdf
TEX_FLAGS   = -interaction=nonstopmode -halt-on-error -file-line-error

all: bib yaml json plots pdf

.PHONY: all bib yaml json plots pdf pdf_file web test tests test\:all clean
.PHONY: test\:bibtex test\:lint test\:keywords test\:keys test\:spelling test\:templates test\:doi-presence test\:doi
.DELETE_ON_ERROR:

bib: $(BIB_EXPORT)
yaml: $(YAML_FILE)
json: $(JSON_FILE)
plots: $(FREQ_PLOT)
pdf pdf_file: $(PDF_FILE)

# Recompute addition dates even if only the Git history changed.
web: $(PDF_FILE) $(JSON_FILE)
	BIBER="$(BIBER)" $(PYTHON) scripts/publications.py "$(JSON_FILE)" "$(WEB_FILE)"

$(DIST_DIR) $(DIST_DIR)/figures $(PDF_BUILD) $(PLOT_BUILD):
	mkdir -p "$@"

$(BIB_EXPORT): $(BIB_FILE) Makefile | $(DIST_DIR)
	cp "$<" "$@"

$(YAML_FILE): $(BIB_FILE) Makefile | $(DIST_DIR)
	$(PANDOC) "$<" -s -f biblatex -t markdown -o "$@"

$(JSON_FILE): $(BIB_FILE) Makefile | $(DIST_DIR)
	$(PANDOC) "$<" -s -f biblatex -t csljson -o "$@"

$(STATS_FILE): $(JSON_FILE) scripts/plot.py Makefile | $(PLOT_BUILD)
	$(PYTHON) scripts/plot.py "$<" "$@"

$(PLOT_BUILD)/frequency.pdf: $(STATS_FILE) latex/frequency.tex latex/theme.tex Makefile | $(PLOT_BUILD)
	cp latex/theme.tex "$(PLOT_BUILD)/theme.tex"
	cd "$(PLOT_BUILD)" && $(PDFLATEX) $(TEX_FLAGS) "$(abspath latex/frequency.tex)"

$(FREQ_PLOT): $(PLOT_BUILD)/frequency.pdf | $(DIST_DIR)/figures
	cp "$<" "$@"

$(KEYWORD_MAP): $(DATA_DIR)/keywords.csv scripts/keywords.py Makefile | $(PDF_BUILD)
	$(PYTHON) scripts/keywords.py "$<" > "$@"

# Depend on the internal PDF too: removing build/ must trigger a fresh build,
# even when an exported PDF remains. Directory mtimes are order-only dependencies.
$(PDF_BUILD)/tms-bibliography.pdf: $(BIB_FILE) latex/tms-bibliography.tex latex/theme.tex $(KEYWORD_MAP) $(STATS_FILE) $(FREQ_PLOT) Makefile | $(PDF_BUILD)
	cp "$(BIB_FILE)" "$(PDF_BUILD)/tms.bib"
	cp latex/theme.tex "$(PDF_BUILD)/theme.tex"
	cp "$(STATS_FILE)" "$(PDF_BUILD)/statistics.tex"
	cp "$(FREQ_PLOT)" "$(PDF_BUILD)/frequency.pdf"
	cd "$(PDF_BUILD)" && $(PDFLATEX) $(TEX_FLAGS) "$(abspath latex/tms-bibliography.tex)"
	cd "$(PDF_BUILD)" && $(BIBER) --noconf tms-bibliography
	cd "$(PDF_BUILD)" && $(PDFLATEX) $(TEX_FLAGS) "$(abspath latex/tms-bibliography.tex)"
	cd "$(PDF_BUILD)" && $(PDFLATEX) $(TEX_FLAGS) "$(abspath latex/tms-bibliography.tex)"

$(PDF_FILE): $(PDF_BUILD)/tms-bibliography.pdf | $(DIST_DIR)
	cp "$<" "$@"

# Each target runs scripts/test-<name>.py over the source bibliography.
# The runner displays progress and continues after failures.
test tests test\:all:
	@$(PYTHON) scripts/test-all.py --make "$(MAKE)"

test\:bibtex:
	@BIBTEX="$(BIBTEX)" BIBER="$(BIBER)" $(PYTHON) scripts/test-bibtex.py "$(BIB_FILE)"

test\:lint:
	@BIBER="$(BIBER)" $(PYTHON) scripts/test-lint.py "$(BIB_FILE)"

test\:keywords:
	@BIBER="$(BIBER)" $(PYTHON) scripts/test-keywords.py "$(BIB_FILE)"

test\:keys:
	@BIBER="$(BIBER)" $(PYTHON) scripts/test-keys.py "$(BIB_FILE)"

test\:spelling:
	@BIBER="$(BIBER)" $(PYTHON) scripts/test-spelling.py "$(BIB_FILE)"

test\:templates:
	@BIBER="$(BIBER)" $(PYTHON) scripts/test-templates.py "$(BIB_FILE)"

test\:doi-presence:
	@BIBER="$(BIBER)" $(PYTHON) scripts/test-doi-presence.py "$(BIB_FILE)"

test\:doi:
	@PANDOC="$(PANDOC)" CURL="$(CURL)" $(PYTHON) scripts/test-doi.py "$(BIB_FILE)" --report "$(BUILD_DIR)/tests/doi-report.tsv" $(DOI_FLAGS)

clean:
	rm -f "$(BIB_EXPORT)" "$(YAML_FILE)" "$(JSON_FILE)" "$(WEB_FILE)" "$(PDF_FILE)" "$(FREQ_PLOT)"
	rm -rf "$(PDF_BUILD)" "$(PLOT_BUILD)" "$(BUILD_DIR)/tests"
