.PHONY: build test demo grafico serve assets check clean

build:
	./bin/ara754 --version

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara754 demo

grafico:
	./bin/ara754 grafico assets/grafico.svg

serve:
	./bin/ara754 serve exemplo/mocks.json

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara754 grafico /tmp/ara754-grafico-check.svg
	diff assets/grafico.svg /tmp/ara754-grafico-check.svg
	./bin/ara754 demo > /dev/null
	./bin/ara754 simular exemplo/mocks.json > /dev/null

clean:
	find . -name __pycache__ -type d -exec rm -rf {} +
