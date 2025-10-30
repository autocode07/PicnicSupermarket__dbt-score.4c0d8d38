"""Module computing scores."""

from __future__ import annotations

import typing
from dataclasses import dataclass

from dbt_score.config import Config

if typing.TYPE_CHECKING:
    from dbt_score.evaluation import ModelResultsType
from dbt_score.rule import RuleViolation, Severity


@dataclass
class Score:
    """Class representing a score."""

    value: float
    badge: str


class Scorer:
    """Logic for computing scores."""

    # This magic number comes from rule severity.
    # Assuming a rule violation:
    # - A low severity yields a score 2/3
    # - A medium severity yields a score 1/3
    # - A high severity yields a score 0/3
    score_cardinality = 3

    min_score = 0.0
    max_score = 10.0

    def __init__(self, config: Config) -> None:
        """Create a Scorer object."""
        self._config = config

    def score_model(self, model_results: ModelResultsType) -> Score:
        """Compute the score of a given model."""
        # Check for critical violations first
        for violation in model_results.violations:
            if violation.severity == Severity.CRITICAL:
                return Score(self.min_score, self._badge(self.min_score))
    
        # Calculate score based on violations
        total_violations = len(model_results.violations)
        if total_violations == 0:
            score_value = self.max_score
        else:
            # Calculate penalty based on severity
            total_penalty = 0
            for violation in model_results.violations:
                if violation.severity == Severity.HIGH:
                    total_penalty += self.score_cardinality  # 3/3 penalty
                elif violation.severity == Severity.MEDIUM:
                    total_penalty += 2  # 2/3 penalty  
                elif violation.severity == Severity.LOW:
                    total_penalty += 1  # 1/3 penalty
        
            # Calculate final score
            penalty_per_violation = self.max_score / self.score_cardinality
            total_score_penalty = total_penalty * penalty_per_violation
            score_value = max(self.min_score, self.max_score - total_score_penalty)
    
        return Score(score_value, self._badge(score_value))

    def score_aggregate_models(self, scores: list[Score]) -> Score:
        """Compute the score of a list of models."""
        actual_scores = [s.value for s in scores]
        if 0.0 in actual_scores:
            # Any model with a CRITICAL violation makes the project score 0
            score = Score(self.min_score, self._badge(self.min_score))
        elif len(actual_scores) == 0:
            score = Score(self.max_score, self._badge(self.max_score))
        else:
            average_score = sum(actual_scores) / len(actual_scores)
            score = Score(average_score, self._badge(average_score))
        return score

    def _badge(self, score: float) -> str:
        """Compute the badge of a given score."""
        if score >= self._config.badge_config.first.threshold:
            return self._config.badge_config.first.icon
        elif score >= self._config.badge_config.second.threshold:
            return self._config.badge_config.second.icon
        elif score >= self._config.badge_config.third.threshold:
            return self._config.badge_config.third.icon
        else:
            return self._config.badge_config.wip.icon
