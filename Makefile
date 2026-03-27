.PHONY: compile run-loanproc run-loanrate clean

compile:
	cobc -x -free programs/LOANPROC.CBL -o bin/LOANPROC
	cobc -x -free programs/LOANRATE.CBL -o bin/LOANRATE
	cobc -x -free programs/LOANPYMT.CBL -o bin/LOANPYMT

run-loanproc:
	./bin/LOANPROC

run-loanrate:
	./bin/LOANRATE

clean:
	rm -f bin/* *.lst *.o
