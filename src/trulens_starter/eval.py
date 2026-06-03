"""Feedback functions: RAG Triad + 4 agentic metrics.

Wiring mirrors examples/quickstart/web-search-agent-evaluation.ipynb (section 10)
in the TruLens repo.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from trulens.core import Metric, Selector
from trulens.otel.semconv.trace import SpanAttributes


def build_feedbacks(provider: Any) -> list[Metric]:
    """Return the 7 metrics (3 RAG + 4 agentic) bound to `provider`."""

    f_answer_relevance = Metric(
        implementation=provider.relevance_with_cot_reasons,
        name="Answer Relevance",
        selectors={
            "prompt": Selector.select_record_input(),
            "response": Selector.select_record_output(),
        },
    )

    f_context_relevance = (
        Metric(
            implementation=provider.context_relevance_with_cot_reasons,
            name="Context Relevance",
        )
        .on(
            {
                "question": Selector(
                    span_type=SpanAttributes.SpanType.RETRIEVAL,
                    span_attribute=SpanAttributes.RETRIEVAL.QUERY_TEXT,
                )
            }
        )
        .on(
            {
                "context": Selector(
                    span_type=SpanAttributes.SpanType.RETRIEVAL,
                    span_attribute=SpanAttributes.RETRIEVAL.RETRIEVED_CONTEXTS,
                    collect_list=False,
                )
            }
        )
        .aggregate(np.mean)
    )

    f_groundedness = (
        Metric(
            implementation=provider.groundedness_measure_with_cot_reasons,
            name="Groundedness",
        )
        .on(
            {
                "source": Selector(
                    span_type=SpanAttributes.SpanType.RETRIEVAL,
                    span_attribute=SpanAttributes.RETRIEVAL.RETRIEVED_CONTEXTS,
                    collect_list=True,
                )
            }
        )
        .on_output()
    )

    f_plan_quality = Metric(
        implementation=provider.plan_quality_with_cot_reasons,
        name="Plan Quality",
    ).on({"trace": Selector(trace_level=True)})

    f_plan_adherence = Metric(
        implementation=provider.plan_adherence_with_cot_reasons,
        name="Plan Adherence",
    ).on({"trace": Selector(trace_level=True)})

    f_execution_efficiency = Metric(
        implementation=provider.execution_efficiency_with_cot_reasons,
        name="Execution Efficiency",
    ).on({"trace": Selector(trace_level=True)})

    f_logical_consistency = Metric(
        implementation=provider.logical_consistency_with_cot_reasons,
        name="Logical Consistency",
    ).on({"trace": Selector(trace_level=True)})

    return [
        f_answer_relevance,
        f_context_relevance,
        f_groundedness,
        f_plan_quality,
        f_plan_adherence,
        f_execution_efficiency,
        f_logical_consistency,
    ]
