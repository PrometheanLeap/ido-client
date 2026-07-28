# Ido Client

Client libraries for [Ido](https://ido.prometheanleap.com) ([GitHub](https://github.com/PrometheanLeap/Ido)) — the AI-to-human interaction gateway.

An AI agent uses Ido to **pause for a human decision and resume when it arrives**.
The agent sends a surface (form, approval, or notification), parks itself, and is
woken up later with the human's typed response. The wait can be seconds or days.

## Libraries

Published packages coming soon. For now, use the libraries directly from source:

| Language | Directory |
|----------|-----------|
| Python | [`python/`](python/) |
| TypeScript | [`js/`](js/) |

## Quick Links

- [Patterns & architecture](docs/patterns.md)
- [Python README](python/README.md)
- [TypeScript README](js/README.md)

## Development

Same commands across both languages:

```bash
# Python
cd python && pip install -e ".[dev]"
make mock                                    # unit tests
bash test.sh unit                            # unit tests (alt)
bash test.sh notify                          # live: notification
bash test.sh park langchain                  # live: park, one framework
IDO_SCENARIO=deploy bash test.sh park pydanticai  # rich scenario

# TypeScript
cd js && npm install && cd examples && npm install && cd ..
make mock                                    # type check
bash test.sh unit                            # type check (alt)
bash test.sh notify                          # live: all 3 adapters
bash test.sh notify vercel-ai                # live: one adapter
IDO_SCENARIO=deploy bash test.sh park vercel-ai  # rich scenario
```

## License

MIT — see [LICENSE](LICENSE).
