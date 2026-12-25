FLAGS = -std=c++17 -Wall -Wextra -Wpedantic -Werror -ffp-contract=off -Iinclude
OPT = -O3
DIR = build
HEADERS = $(wildcard include/dx/*.hpp tests/*.hpp)
.PHONY: test sanitize

test: $(DIR)/check $(DIR)/cycle
	$(DIR)/check
	$(DIR)/cycle

$(DIR)/%: tests/%.cpp $(HEADERS)
	mkdir -p $(DIR)
	$(CXX) $(FLAGS) $(OPT) $< -o $@

sanitize:
	$(MAKE) test OPT="-O1 -g -fsanitize=undefined -fno-sanitize-recover=all" DIR=build/ubsan
