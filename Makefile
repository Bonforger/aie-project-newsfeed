.PHONY: build-DailyNewsFunction

build-DailyNewsFunction:
	pip install --disable-pip-version-check --no-compile --target "$(ARTIFACTS_DIR)" -r requirements.txt
	cp -R src "$(ARTIFACTS_DIR)/src"
