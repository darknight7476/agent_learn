import argparse
import json
import time
from pathlib import Path

from app.agent.graph import build_graph
from app.schemas.plan import TaskStatus


def run_research(question: str) -> tuple[dict, dict]:
    start = time.perf_counter()
    result = build_graph().invoke({'question': question})
    elapsed = time.perf_counter() - start
    plan = result.get('plan')
    tasks = plan.tasks if plan else []
    metrics = {
        'question': question,
        'duration_seconds': round(elapsed, 2),
        'status': result.get('status'),
        'retry_count': result.get('retry_count', 0),
        'replan_count': result.get('replan_count', 0),
        'task_count': len(tasks),
        'completed_tasks': sum(1 for t in tasks if t.status == TaskStatus.COMPLETED),
        'failed_tasks': sum(1 for t in tasks if t.status == TaskStatus.FAILED),
        'pending_tasks': sum(1 for t in tasks if t.status == TaskStatus.PENDING),
        'source_count': len(result.get('sources') or {}),
        'draft_chars': len(result.get('draft') or ''),
        'report_chars': len(result.get('report') or ''),
    }
    return result, metrics


def main() -> None:
    parser = argparse.ArgumentParser(description='Research Agent V1')
    parser.add_argument('question', nargs='?', default='什么是 Agent Memory？当前有哪些主流实现方式？')
    parser.add_argument(
        '--out',
        default=str(Path(__file__).resolve().parents[1] / 'outputs' / 'day6_research_run.json'),
    )
    args = parser.parse_args()

    result, metrics = run_research(args.question)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {'metrics': metrics, 'report': result.get('report', '')}
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    print(result.get('report', ''))
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    print(f'输出已保存：{out_path}')


if __name__ == '__main__':
    main()