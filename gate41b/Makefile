FLAGS = -std=c++17 -I../core/include -Wall -Wextra -Wpedantic -Werror -ffp-contract=off -march=x86-64-v3
OPT = -O3
DIR = build
.PHONY: all sanitize
all: $(DIR)/dxj
$(DIR)/dxj: dxj.cpp model.hpp fast.hpp range.hpp ../gate41/jpeg.hpp ../core/tests/reference.hpp $(wildcard ../core/include/dx/*.hpp)
	mkdir -p $(DIR)
	$(CXX) $(FLAGS) $(OPT) $< -o $@ -lzstd -lcrypto
sanitize:
	$(MAKE) all OPT="-O1 -g -fsanitize=undefined -fno-sanitize-recover=all" DIR=build/ubsan
