# dokan-toolkit C++17 port
#
#   make test     regenerate cases.h from ../../conformance/fixtures.json,
#                 build the conformance test with ASan+UBSan, run it
#   make example  build and run example.cpp
#   make clean
#
# Override the compiler with e.g. `make test CXX=clang++`.

CXX = g++
PYTHON ?= python3
CXXFLAGS = -std=c++17 -O2 -Wall -Wextra -Werror
SANITIZE = -fsanitize=address,undefined -fno-sanitize-recover=all -g

.PHONY: test example clean

test:
	$(PYTHON) gen_cases.py
	$(CXX) $(CXXFLAGS) $(SANITIZE) dokan.cpp test_conformance.cpp -o test_conformance
	./test_conformance

example:
	$(CXX) $(CXXFLAGS) $(SANITIZE) dokan.cpp example.cpp -o example
	./example

clean:
	rm -f test_conformance example
