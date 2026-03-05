"""AI Router - Intelligent Provider Selection"""

from enum import Enum
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field

from src.core.base import ProviderType, TaskType, ProviderStatus


class RoutingStrategy(str, Enum):
    """Routing strategies for AI provider selection"""
    AUTO = "auto"
    COST_OPTIMIZED = "cost_optimized"
    QUALITY_OPTIMIZED = "quality_optimized"
    SPEED_OPTIMIZED = "speed_optimized"
    LOCAL_FIRST = "local_first"
    CLOUD_FIRST = "cloud_first"
    ROUND_ROBIN = "round_robin"


@dataclass
class ProviderMetrics:
    """Metrics for provider performance"""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_latency_ms: float = 0.0
    total_tokens: int = 0
    
    @property
    def avg_latency_ms(self) -> float:
        if self.successful_requests == 0:
            return 0.0
        return self.total_latency_ms / self.successful_requests
    
    @property
    def success_rate(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return self.successful_requests / self.total_requests


@dataclass
class RoutingRule:
    """Routing rule for provider selection"""
    task_types: List[TaskType]
    preferred_provider: ProviderType
    fallback_provider: Optional[ProviderType] = None
    conditions: Dict[str, Any] = field(default_factory=dict)


class AIRouter:
    """
    AI Router for intelligent provider selection
    
    Supports multiple routing strategies and automatic failover.
    """
    
    DEFAULT_TASK_ROUTING = {
        TaskType.TEXT_GENERATION: ProviderType.AUTO,
        TaskType.CODE_GENERATION: ProviderType.GOOGLE,
        TaskType.CHAT: ProviderType.AUTO,
        TaskType.MULTIMODAL: ProviderType.GOOGLE,
        TaskType.EMBEDDING: ProviderType.GOOGLE,
        TaskType.SPEECH_TO_TEXT: ProviderType.LOCAL,
        TaskType.TRANSLATION: ProviderType.AUTO,
    }
    
    COST_OPTIMIZED_ROUTING = {
        TaskType.TEXT_GENERATION: ProviderType.LOCAL,
        TaskType.CODE_GENERATION: ProviderType.LOCAL,
        TaskType.CHAT: ProviderType.LOCAL,
        TaskType.MULTIMODAL: ProviderType.GOOGLE,
        TaskType.SPEECH_TO_TEXT: ProviderType.LOCAL,
        TaskType.TRANSLATION: ProviderType.LOCAL,
    }
    
    QUALITY_OPTIMIZED_ROUTING = {
        TaskType.TEXT_GENERATION: ProviderType.GOOGLE,
        TaskType.CODE_GENERATION: ProviderType.GOOGLE,
        TaskType.CHAT: ProviderType.GOOGLE,
        TaskType.MULTIMODAL: ProviderType.GOOGLE,
        TaskType.SPEECH_TO_TEXT: ProviderType.LOCAL,
        TaskType.TRANSLATION: ProviderType.GOOGLE,
    }
    
    def __init__(
        self,
        strategy: RoutingStrategy = RoutingStrategy.AUTO,
        custom_rules: Optional[List[RoutingRule]] = None,
    ):
        self.strategy = strategy
        self.custom_rules = custom_rules or []
        self._provider_status: Dict[ProviderType, ProviderStatus] = {}
        self._provider_metrics: Dict[ProviderType, ProviderMetrics] = {
            ProviderType.GOOGLE: ProviderMetrics(),
            ProviderType.LOCAL: ProviderMetrics(),
        }
        self._round_robin_index = 0
    
    def select_provider(
        self,
        task_type: TaskType,
        provider_status: Optional[Dict[ProviderType, ProviderStatus]] = None,
        force_provider: Optional[ProviderType] = None,
    ) -> ProviderType:
        """Select the best provider for a task"""
        
        if force_provider and force_provider != ProviderType.AUTO:
            return force_provider
        
        if provider_status:
            self._provider_status = provider_status
        
        for rule in self.custom_rules:
            if task_type in rule.task_types:
                if self._check_conditions(rule.conditions):
                    provider = rule.preferred_provider
                    if self._is_provider_available(provider):
                        return provider
                    elif rule.fallback_provider:
                        return rule.fallback_provider
        
        if self.strategy == RoutingStrategy.AUTO:
            return self._auto_select(task_type)
        elif self.strategy == RoutingStrategy.COST_OPTIMIZED:
            return self._cost_optimized_select(task_type)
        elif self.strategy == RoutingStrategy.QUALITY_OPTIMIZED:
            return self._quality_optimized_select(task_type)
        elif self.strategy == RoutingStrategy.SPEED_OPTIMIZED:
            return self._speed_optimized_select(task_type)
        elif self.strategy == RoutingStrategy.LOCAL_FIRST:
            return self._local_first_select(task_type)
        elif self.strategy == RoutingStrategy.CLOUD_FIRST:
            return self._cloud_first_select(task_type)
        elif self.strategy == RoutingStrategy.ROUND_ROBIN:
            return self._round_robin_select()
        
        return ProviderType.GOOGLE
    
    def _auto_select(self, task_type: TaskType) -> ProviderType:
        """Automatic selection based on task type and availability"""
        preferred = self.DEFAULT_TASK_ROUTING.get(task_type, ProviderType.GOOGLE)
        
        if preferred == ProviderType.AUTO:
            if self._is_provider_available(ProviderType.LOCAL):
                local_metrics = self._provider_metrics[ProviderType.LOCAL]
                if local_metrics.success_rate >= 0.9:
                    return ProviderType.LOCAL
            return ProviderType.GOOGLE
        
        if self._is_provider_available(preferred):
            return preferred
        
        return self._get_fallback(preferred)
    
    def _cost_optimized_select(self, task_type: TaskType) -> ProviderType:
        """Select provider to minimize cost (prefer local)"""
        preferred = self.COST_OPTIMIZED_ROUTING.get(task_type, ProviderType.LOCAL)
        
        if self._is_provider_available(preferred):
            return preferred
        
        return self._get_fallback(preferred)
    
    def _quality_optimized_select(self, task_type: TaskType) -> ProviderType:
        """Select provider for best quality (prefer cloud)"""
        preferred = self.QUALITY_OPTIMIZED_ROUTING.get(task_type, ProviderType.GOOGLE)
        
        if self._is_provider_available(preferred):
            return preferred
        
        return self._get_fallback(preferred)
    
    def _speed_optimized_select(self, task_type: TaskType) -> ProviderType:
        """Select provider for best speed"""
        local_metrics = self._provider_metrics.get(ProviderType.LOCAL)
        google_metrics = self._provider_metrics.get(ProviderType.GOOGLE)
        
        if local_metrics and google_metrics:
            if (local_metrics.avg_latency_ms < google_metrics.avg_latency_ms and
                self._is_provider_available(ProviderType.LOCAL)):
                return ProviderType.LOCAL
        
        if self._is_provider_available(ProviderType.LOCAL):
            return ProviderType.LOCAL
        
        return ProviderType.GOOGLE
    
    def _local_first_select(self, task_type: TaskType) -> ProviderType:
        """Always prefer local provider"""
        if self._is_provider_available(ProviderType.LOCAL):
            return ProviderType.LOCAL
        return ProviderType.GOOGLE
    
    def _cloud_first_select(self, task_type: TaskType) -> ProviderType:
        """Always prefer cloud provider"""
        if self._is_provider_available(ProviderType.GOOGLE):
            return ProviderType.GOOGLE
        return ProviderType.LOCAL
    
    def _round_robin_select(self) -> ProviderType:
        """Round-robin selection"""
        providers = [ProviderType.GOOGLE, ProviderType.LOCAL]
        available = [p for p in providers if self._is_provider_available(p)]
        
        if not available:
            return ProviderType.GOOGLE
        
        provider = available[self._round_robin_index % len(available)]
        self._round_robin_index += 1
        return provider
    
    def _is_provider_available(self, provider: ProviderType) -> bool:
        """Check if a provider is available"""
        if provider not in self._provider_status:
            return True
        return self._provider_status[provider].is_available
    
    def _get_fallback(self, current: ProviderType) -> ProviderType:
        """Get fallback provider"""
        if current == ProviderType.LOCAL:
            return ProviderType.GOOGLE
        return ProviderType.LOCAL
    
    def _check_conditions(self, conditions: Dict[str, Any]) -> bool:
        """Check routing conditions"""
        return True
    
    def update_metrics(
        self,
        provider: ProviderType,
        success: bool,
        latency_ms: float,
        tokens: int = 0,
    ) -> None:
        """Update provider metrics"""
        if provider not in self._provider_metrics:
            self._provider_metrics[provider] = ProviderMetrics()
        
        metrics = self._provider_metrics[provider]
        metrics.total_requests += 1
        if success:
            metrics.successful_requests += 1
            metrics.total_latency_ms += latency_ms
            metrics.total_tokens += tokens
        else:
            metrics.failed_requests += 1
    
    def update_status(self, provider: ProviderType, status: ProviderStatus) -> None:
        """Update provider status"""
        self._provider_status[provider] = status
    
    def get_metrics(self) -> Dict[ProviderType, ProviderMetrics]:
        """Get all provider metrics"""
        return self._provider_metrics.copy()
