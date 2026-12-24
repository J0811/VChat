.PHONY: run test
libmw.dylib: mw.c mw.h
	clang -std=c11 -Wall -Wextra -Werror -Os -dynamiclib mw.c -o $@
run: libmw.dylib
	python3 sim.py
test: libmw.dylib
	python3 -m unittest -v
