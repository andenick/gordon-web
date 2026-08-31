# Anu replication pipeline for Gordon
# Key-free main path; BLS_API_KEY (free registration) speeds up L02.

PYTHON ?= python

.PHONY: all loaders processors validate clean

all: loaders processors validate

loaders:
	$(PYTHON) scripts/L01_fetch_fred.py
	$(PYTHON) scripts/L02_fetch_bls_cpi.py
	$(PYTHON) scripts/L03_fetch_specials.py

processors:
	$(PYTHON) scripts/P01_harmonize.py
	$(PYTHON) scripts/P02_derived.py

validate:
	$(PYTHON) scripts/V01_validate.py

clean:
	rm -rf data/raw data/processed data/validation
