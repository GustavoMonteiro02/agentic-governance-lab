from src.evaluation.runner import run_evaluation


def main() -> None:
    result = run_evaluation(save=True)
    summary = result["summary"]
    for item in result["results"]:
        status = "PASS" if item.get("passed") else "FAIL"
        print(f"{item.get('id')}: {status}")
        if item.get("error"):
            print(f"  error: {item['error']}")

    print(f"\nPassed {summary['passed']}/{summary['total']} ({summary['pass_rate'] * 100:.1f}%)")
    print(f"Results saved to data/eval_results/{result['run_id']}.json")


if __name__ == "__main__":
    main()
