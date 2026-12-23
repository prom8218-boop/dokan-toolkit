# dokan-toolkit C11 port
#
#   make test     regenerate cases.h from ../../conformance/fixtures.json,
#                 build the conformance test with ASan+UBSan, run it
#   make example  build and run example.c
#   make clean
#
# Override the compiler with e.g. `make test CC=clang`.

CC = gcc
PYTHON ?= python3
CFLAGS = -std=c11 -O2 -Wall -Wextra -Werror
SANITIZE = -fsanitize=address,undefined -fno-sanitize-recover=all -g

.PHONY: test example clean

test:
	$(PYTHON) gen_cases.py
	$(CC) $(CFLAGS) $(SANITIZE) dokan.c test_conformance.c -o test_conformance
	./test_conformance

example:
	$(CC) $(CFLAGS) $(SANITIZE) dokan.c example.c -o example
	./example

clean:
	rm -f test_conformance example
