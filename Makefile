.PHONY: db test ios-sync clean

# Build the read-only artifacts from the offline sample fixture.
db:
	cd pipeline && python build_db.py && python build_abbreviations.py

# Run the pipeline + validation-gate tests.
test:
	python -m pytest tests/ -q

# Copy artifacts into the iOS app's bundled Resources.
ios-sync: db
	./ios/copy_artifacts.sh

clean:
	rm -f pipeline/out/airports.sqlite pipeline/out/abbreviations.json
	rm -rf pipeline/data/cycle .pytest_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
