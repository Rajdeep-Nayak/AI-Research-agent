"""Run a research job in the terminal:  python -m research_agent "your question" """

import sys

from dotenv import load_dotenv


def main() -> None:
    load_dotenv()
    from research_agent.graph import build_graph
    from research_agent.session import ResearchSession

    question = " ".join(sys.argv[1:]) or input("What should I research? ")
    session = ResearchSession(build_graph())
    step = session.start(question)
    while step.pending:
        if step.pending["type"] == "clarify":
            print("\nA few questions first:")
            for q in step.pending["questions"]:
                print(f"  - {q}")
            step = session.resume(step.thread_id, input("\nYour answers: "))
        else:
            print("\nResearch plan:")
            for i, q in enumerate(step.pending["plan"], start=1):
                print(f"  {i}. {q}")
            edit = input("\nPress Enter to approve, or type a new plan with steps separated by ';': ").strip()
            answer = {"plan": edit.split(";")} if edit else {"approved": True}
            step = session.resume(step.thread_id, answer)
    print("\n" + (step.report or "No report produced."))


if __name__ == "__main__":
    main()
