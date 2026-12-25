FLAGS = -std=c++17 -I../core/include -Wall -Wextra -Wpedantic -Werror -ffp-contract=off
OPT = -O3
DIR = build
.PHONY: all sanitize
all: $(DIR)/dxj
$(DIR)/dxj: dxj.cpp model.hpp jpeg.hpp ../core/tests/reference.hpp $(wildcard ../core/include/dx/*.hpp)
	mkdir -p $(DIR)
	$(CXX) $(FLAGS) $(OPT) $< -o $@ -lzstd -lcrypto
sanitize:
	$(MAKE) all OPT="-O1 -g -fsanitize=undefined -fno-sanitize-recover=all" DIR=build/ubsan
