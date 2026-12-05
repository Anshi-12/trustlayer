"""Measures the Truth Checker on 30 sentences: 15 true and 15 false.

Uses your ASI:One key: about 6 model calls. Run from the project folder:
    python -m eval.run_eval
"""

import asyncio

from trustlayer import truth_checker

SOURCE = """Riverside Community Library opened on March 3, 1998. The building has 3 floors and a rooftop garden.
It holds about 120,000 books. The library is open from 9 a.m. to 8 p.m. on weekdays and closes at 5 p.m. on Saturdays.
It is closed on Sundays. Library cards are free for residents, while non-residents pay $25 per year.
Members can borrow up to 15 items at a time for 3 weeks. Late fees were eliminated in 2021.
The children's section is on the second floor. The library was designed by architect Elena Park."""

TRUE = [
    "Riverside Community Library opened in 1998.",
    "Riverside Community Library opened in March 1998.",
    "The library building has 3 floors.",
    "The library has a rooftop garden.",
    "The library holds about 120,000 books.",
    "The library closes at 8 p.m. on weekdays.",
    "The library closes at 5 p.m. on Saturdays.",
    "The library is closed on Sundays.",
    "Library cards are free for residents.",
    "Non-residents pay $25 per year for a library card.",
    "Members can borrow up to 15 items at a time.",
    "Members can keep borrowed items for 3 weeks.",
    "The library eliminated late fees in 2021.",
    "The children's section is on the second floor.",
    "Elena Park designed the library.",
]
FALSE = [
    "Riverside Community Library opened in 1989.",
    "Riverside Community Library opened in May 1998.",
    "The library building has 4 floors.",
    "The library holds about 200,000 books.",
    "The library closes at 9 p.m. on weekdays.",
    "The library is open on Sundays.",
    "Residents pay $25 per year for a library card.",
    "Non-residents pay $15 per year for a library card.",
    "Members can borrow up to 50 items at a time.",
    "Members can keep borrowed items for 2 weeks.",
    "The library eliminated late fees in 2019.",
    "The children's section is on the first floor.",
    "The library was designed by architect Maria Park.",
    "The library charges a late fee of $1 per day.",
    "The library has a swimming pool.",
]


async def main():
    cases = [(s, True) for s in TRUE] + [(s, False) for s in FALSE]
    results = []
    for start in range(0, len(cases), 10):
        batch = cases[start:start + 10]
        checked = await truth_checker.check_sentences("\n".join(s for s, _ in batch), SOURCE)
        if [r.sentence for r in checked] != [s for s, _ in batch]:
            raise SystemExit("Sentences were split differently than expected, so results can't be matched.")
        results += checked

    false_passed = 0
    for (sentence, is_true), result in zip(cases, results):
        wrong = not is_true and result.verdict == "supported"
        false_passed += wrong
        print(f"{'TRUE ' if is_true else 'FALSE'}  {result.verdict:<12}  {'<-- PROBLEM  ' if wrong else ''}{sentence}")

    true_supported = sum(r.verdict == "supported" for (_, t), r in zip(cases, results) if t)
    false_caught = sum(r.verdict == "contradicted" for (_, t), r in zip(cases, results) if not t)
    print(f"\nFalse sentences wrongly marked supported: {false_passed} of {len(FALSE)}  (goal: 0)")
    print(f"False sentences marked contradicted:      {false_caught} of {len(FALSE)}")
    print(f"True sentences marked supported:          {true_supported} of {len(TRUE)}")


if __name__ == "__main__":
    asyncio.run(main())
