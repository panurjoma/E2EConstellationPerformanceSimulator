LIKEC4_IMAGE ?= likec4/likec4
DIAGRAMS_DIR ?= docs/diagrams
PORT         ?= 5173

.PHONY: c4-serve c4-build c4-validate

# Local LikeC4 web server with live reload: http://localhost:$(PORT)
c4-serve:
	docker run --rm --init -t \
		-v $(CURDIR)/$(DIAGRAMS_DIR):/data \
		-p $(PORT):5173 \
		-e CHOKIDAR_USEPOLLING=1 -e CHOKIDAR_INTERVAL=200 \
		$(LIKEC4_IMAGE) start

# Static site into $(DIAGRAMS_DIR)/dist
c4-build:
	docker run --rm -t -v $(CURDIR)/$(DIAGRAMS_DIR):/data $(LIKEC4_IMAGE) build -o dist

c4-validate:
	docker run --rm -t -v $(CURDIR)/$(DIAGRAMS_DIR):/data $(LIKEC4_IMAGE) validate
