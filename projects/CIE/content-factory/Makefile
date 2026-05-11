# Content-factory local checks (optional; requires jsonschema — see requirements-dev.txt)

.PHONY: help validate-theme-ch05 validate-theme-demo validate-llm-review-ch05 llm-review-dry-ch05

help:
	@echo "Targets: validate-theme-ch05 validate-theme-demo validate-llm-review-ch05 llm-review-dry-ch05"

validate-theme-ch05:
	python3 tools/run/validate_theme_candidates.py --run-dir runs/2026-05-08_daodejing-ddj-ch05

validate-theme-demo:
	python3 tools/run/validate_theme_candidates.py --run-dir runs/demo_run

validate-llm-review-ch05:
	python3 tools/run/validate_llm_article_review.py --run-dir runs/2026-05-08_daodejing-ddj-ch05

llm-review-dry-ch05:
	python3 tools/run/llm_article_pipeline_review.py --run-dir runs/2026-05-08_daodejing-ddj-ch05 --stage B --dry-run
