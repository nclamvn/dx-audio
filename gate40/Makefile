CXXFLAGS := -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Werror
build/replay: replay.cpp ../gate36/context.hpp $(wildcard ../core/include/dx/*.hpp)
	mkdir -p build
	$(CXX) $(CXXFLAGS) -I../core/include $< -o $@
