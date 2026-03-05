"""Tests for AI Router"""

import pytest

from skills.ai_orchestrator.router import (
    AIRouter,
    RoutingStrategy,
    ProviderMetrics,
    RoutingRule,
)
from src.core.base import ProviderType, TaskType, ProviderStatus


class TestProviderMetrics:
    """Tests for ProviderMetrics"""
    
    def test_default_metrics(self):
        metrics = ProviderMetrics()
        
        assert metrics.total_requests == 0
        assert metrics.successful_requests == 0
        assert metrics.failed_requests == 0
        assert metrics.avg_latency_ms == 0.0
        assert metrics.success_rate == 0.0
    
    def test_avg_latency(self):
        metrics = ProviderMetrics(
            total_requests=2,
            successful_requests=2,
            total_latency_ms=200.0,
        )
        
        assert metrics.avg_latency_ms == 100.0
    
    def test_success_rate(self):
        metrics = ProviderMetrics(
            total_requests=10,
            successful_requests=8,
            failed_requests=2,
        )
        
        assert metrics.success_rate == 0.8


class TestAIRouter:
    """Tests for AIRouter"""
    
    def test_default_strategy(self):
        router = AIRouter()
        
        assert router.strategy == RoutingStrategy.AUTO
    
    def test_custom_strategy(self):
        router = AIRouter(strategy=RoutingStrategy.COST_OPTIMIZED)
        
        assert router.strategy == RoutingStrategy.COST_OPTIMIZED
    
    def test_select_provider_auto(self):
        router = AIRouter(strategy=RoutingStrategy.AUTO)
        
        provider = router.select_provider(TaskType.TEXT_GENERATION)
        
        assert provider in [ProviderType.GOOGLE, ProviderType.LOCAL]
    
    def test_select_provider_force(self):
        router = AIRouter()
        
        provider = router.select_provider(
            TaskType.TEXT_GENERATION,
            force_provider=ProviderType.LOCAL,
        )
        
        assert provider == ProviderType.LOCAL
    
    def test_cost_optimized_prefers_local(self):
        router = AIRouter(strategy=RoutingStrategy.COST_OPTIMIZED)
        
        provider = router.select_provider(TaskType.TEXT_GENERATION)
        
        assert provider == ProviderType.LOCAL
    
    def test_quality_optimized_prefers_google(self):
        router = AIRouter(strategy=RoutingStrategy.QUALITY_OPTIMIZED)
        
        provider = router.select_provider(TaskType.TEXT_GENERATION)
        
        assert provider == ProviderType.GOOGLE
    
    def test_local_first_strategy(self):
        router = AIRouter(strategy=RoutingStrategy.LOCAL_FIRST)
        
        provider = router.select_provider(TaskType.CODE_GENERATION)
        
        assert provider == ProviderType.LOCAL
    
    def test_cloud_first_strategy(self):
        router = AIRouter(strategy=RoutingStrategy.CLOUD_FIRST)
        
        provider = router.select_provider(TaskType.CODE_GENERATION)
        
        assert provider == ProviderType.GOOGLE
    
    def test_round_robin(self):
        router = AIRouter(strategy=RoutingStrategy.ROUND_ROBIN)
        
        providers = [
            router.select_provider(TaskType.TEXT_GENERATION)
            for _ in range(4)
        ]
        
        assert ProviderType.GOOGLE in providers
        assert ProviderType.LOCAL in providers
    
    def test_update_metrics(self):
        router = AIRouter()
        
        router.update_metrics(ProviderType.GOOGLE, success=True, latency_ms=100.0, tokens=50)
        router.update_metrics(ProviderType.GOOGLE, success=True, latency_ms=200.0, tokens=100)
        router.update_metrics(ProviderType.GOOGLE, success=False, latency_ms=0)
        
        metrics = router.get_metrics()[ProviderType.GOOGLE]
        
        assert metrics.total_requests == 3
        assert metrics.successful_requests == 2
        assert metrics.failed_requests == 1
        assert metrics.avg_latency_ms == 150.0
        assert metrics.total_tokens == 150
    
    def test_update_status(self):
        router = AIRouter()
        
        status = ProviderStatus(
            provider_type=ProviderType.LOCAL,
            is_available=False,
            error="Connection refused",
        )
        
        router.update_status(ProviderType.LOCAL, status)
        
        provider = router.select_provider(
            TaskType.TEXT_GENERATION,
            provider_status={ProviderType.LOCAL: status},
        )
        
        assert provider == ProviderType.GOOGLE
    
    def test_custom_rules(self):
        rules = [
            RoutingRule(
                task_types=[TaskType.CODE_GENERATION],
                preferred_provider=ProviderType.LOCAL,
                fallback_provider=ProviderType.GOOGLE,
            )
        ]
        
        router = AIRouter(custom_rules=rules)
        
        provider = router.select_provider(TaskType.CODE_GENERATION)
        
        assert provider == ProviderType.LOCAL
    
    def test_multimodal_always_cloud(self):
        router = AIRouter(strategy=RoutingStrategy.AUTO)
        
        provider = router.select_provider(TaskType.MULTIMODAL)
        
        assert provider == ProviderType.GOOGLE
