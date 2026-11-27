.PHONY: test sim c-test
test: c-test
	python3 -m pytest -q tests
c-test:
	gcc -std=c99 -O2 -Wall -Wextra -o firmware/test_host firmware/test_host.c firmware/aes_masked.c && ./firmware/test_host
sim:
	python3 experiments/run_all.py
