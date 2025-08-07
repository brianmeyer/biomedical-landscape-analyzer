"""Rate limiting utilities for API calls."""

import asyncio
import time
from typing import Dict, Optional
from dataclasses import dataclass


@dataclass
class RateLimitRule:
    """Rate limiting rule configuration."""
    calls_per_second: float
    burst_size: int = 1


class RateLimiter:
    """Token bucket rate limiter for API calls."""
    
    def __init__(self, calls_per_second: float = 3.0, burst_size: int = 1):
        self.calls_per_second = calls_per_second
        self.burst_size = burst_size
        self.tokens = burst_size
        self.last_update = time.time()
    
    async def acquire(self) -> None:
        """Acquire permission to make an API call."""
        now = time.time()
        
        # Add tokens based on elapsed time
        elapsed = now - self.last_update
        self.tokens = min(self.burst_size, self.tokens + elapsed * self.calls_per_second)
        self.last_update = now
        
        # If no tokens available, wait
        if self.tokens < 1:
            wait_time = (1 - self.tokens) / self.calls_per_second
            await asyncio.sleep(wait_time)
            self.tokens = 0
        else:
            self.tokens -= 1


class MultiServiceRateLimiter:
    """Rate limiter for multiple services."""
    
    def __init__(self):
        self.limiters: Dict[str, RateLimiter] = {}
        self.rules: Dict[str, RateLimitRule] = {
            "pubmed": RateLimitRule(calls_per_second=3.0, burst_size=1),
            "groq": RateLimitRule(calls_per_second=10.0, burst_size=5),
            "ncbi": RateLimitRule(calls_per_second=10.0, burst_size=3),
        }
    
    def add_service(self, service_name: str, calls_per_second: float, burst_size: int = 1) -> None:
        """Add a new service to rate limit."""
        self.rules[service_name] = RateLimitRule(calls_per_second, burst_size)
        self.limiters[service_name] = RateLimiter(calls_per_second, burst_size)
    
    async def acquire(self, service_name: str) -> None:
        """Acquire rate limit permission for a service."""
        if service_name not in self.limiters:
            rule = self.rules.get(service_name, RateLimitRule(1.0))
            self.limiters[service_name] = RateLimiter(
                rule.calls_per_second, 
                rule.burst_size
            )
        
        await self.limiters[service_name].acquire()


# Global rate limiter instance
rate_limiter = MultiServiceRateLimiter()