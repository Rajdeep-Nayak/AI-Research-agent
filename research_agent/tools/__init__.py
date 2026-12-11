from collections.abc import Callable

from research_agent.sources import Source

# A searcher takes a query and returns sources. Web and local search share this shape,
# which is what lets the researcher run them side by side and tests swap in fakes.
Searcher = Callable[[str], list[Source]]
