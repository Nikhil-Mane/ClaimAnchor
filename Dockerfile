# syntax=docker/dockerfile:1

FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY claimanchor/ claimanchor/

# The build fails if any test fails.
FROM base AS test
COPY tests/ tests/
COPY samples/ samples/
RUN python -m unittest -v && touch /tmp/tests-passed

FROM base AS runtime
# Copying the marker makes the final image depend on the test stage.
COPY --from=test /tmp/tests-passed /tmp/tests-passed
RUN useradd --uid 10001 --no-create-home appuser
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
ENTRYPOINT ["python", "-m", "claimanchor"]
# 0.0.0.0 is needed inside the container; limit exposure with -p on the host.
CMD ["--serve", "--host", "0.0.0.0"]
