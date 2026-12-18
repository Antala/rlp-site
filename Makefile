.PHONY: test preview

test:
	python3 -m unittest discover -s scripts -p 'test_*.py'
	python3 scripts/check_site.py public

preview:
	python3 -m http.server -d public
