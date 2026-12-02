build:
	mkdir -p build/obj
	python3 -m compileall -q -b -d build/obj src
	cp src/*.py build/obj/
	cat build/obj/*.py > build/sensorproc.bundle

test:
	python3 -m pytest -q

.PHONY: build test
