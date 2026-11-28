.PHONY: test sim c-test fault-lib fault-test campaign-test dfa-test e2e-test attack countermeasure-test tvla clean

test: c-test
	python3 -m pytest -q tests

c-test:
	gcc -std=c99 -O2 -Wall -Wextra -o firmware/test_host firmware/test_host.c firmware/aes_masked.c && ./firmware/test_host

sim:
	python3 experiments/run_all.py

# --- fault injection (simulated) ---

# Shared library of the firmware with the test-only fault hook (-DAES_FAULT).
# The normal builds above never use that macro and are unchanged.
fault-lib:
	python3 -c "from sca import caes; print(caes.build_lib())"

fault-test: fault-lib
	python3 -m pytest -q tests/test_fault.py

campaign-test:
	python3 -m pytest -q tests/test_campaign.py

dfa-test: fault-lib
	python3 -m pytest -q tests/test_dfa.py

e2e-test: fault-lib
	python3 -m pytest -q tests/test_end_to_end.py

# One command: scan -> locate faults -> collect -> recover key -> check.
attack: fault-lib
	python3 experiments/fault_end_to_end.py

countermeasure-test: fault-lib
	python3 -m pytest -q tests/test_countermeasure.py

tvla:
	python3 experiments/run_tvla.py

clean:
	rm -f firmware/test_host
	rm -rf build __pycache__ sca/__pycache__ tests/__pycache__ experiments/__pycache__ .pytest_cache
