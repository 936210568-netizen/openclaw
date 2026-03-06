"""
遗传算法优化器
"""

import numpy as np
from typing import Dict, List, Tuple, Callable, Any
import random
from .param_optimizer import ParamOptimizer, OptimizationResult


class GeneticOptimizer(ParamOptimizer):
    """
    遗传算法优化器
    
    使用遗传算法搜索最优参数组合
    """
    
    def __init__(self,
                 objective: str = 'sharpe',
                 population_size: int = 50,
                 elite_ratio: float = 0.1,
                 mutation_rate: float = 0.1,
                 crossover_rate: float = 0.8,
                 verbose: bool = True):
        """
        初始化遗传算法优化器
        
        Args:
            population_size: 种群大小
            elite_ratio: 精英保留比例
            mutation_rate: 变异率
            crossover_rate: 交叉率
        """
        super().__init__(objective, 1, verbose)
        self.population_size = population_size
        self.elite_ratio = elite_ratio
        self.mutation_rate = mutation_rate
        self.crossover_rate = crossover_rate
    
    def _initialize_population(self) -> List[Dict]:
        """初始化种群"""
        return [self._random_params() for _ in range(self.population_size)]
    
    def _select_parents(self, population: List[Dict], 
                       fitness: List[float]) -> Tuple[Dict, Dict]:
        """
        轮盘赌选择父代
        """
        min_fitness = min(fitness)
        adjusted_fitness = [f - min_fitness + 1e-10 for f in fitness]
        total = sum(adjusted_fitness)
        probs = [f / total for f in adjusted_fitness]
        
        idx1, idx2 = np.random.choice(len(population), 2, p=probs, replace=False)
        return population[idx1], population[idx2]
    
    def _crossover(self, parent1: Dict, parent2: Dict) -> Dict:
        """
        交叉操作
        """
        if random.random() > self.crossover_rate:
            return parent1.copy()
        
        child = {}
        for key in parent1.keys():
            if random.random() < 0.5:
                child[key] = parent1[key]
            else:
                child[key] = parent2[key]
        
        return child
    
    def _mutate(self, individual: Dict) -> Dict:
        """
        变异操作
        """
        mutated = individual.copy()
        
        for key, definition in self.param_space.items():
            if random.random() < self.mutation_rate:
                param_type = definition.get('type', 'float')
                
                if param_type == 'int':
                    delta = np.random.randint(-2, 3)
                    new_val = mutated[key] + delta
                    new_val = max(definition['low'], min(definition['high'], new_val))
                    mutated[key] = int(new_val)
                    
                elif param_type == 'float':
                    range_size = definition['high'] - definition['low']
                    delta = np.random.normal(0, range_size * 0.1)
                    new_val = mutated[key] + delta
                    new_val = max(definition['low'], min(definition['high'], new_val))
                    mutated[key] = new_val
                    
                elif param_type == 'choice':
                    mutated[key] = random.choice(definition['choices'])
        
        return mutated
    
    def optimize(self, eval_func: Callable, n_iterations: int = 50) -> OptimizationResult:
        """
        执行遗传算法优化
        
        Args:
            eval_func: 评估函数
            n_iterations: 迭代代数
        
        Returns:
            优化结果
        """
        if self.verbose:
            print(f"\n🧬 遗传算法优化: {n_iterations} 代, 种群大小 {self.population_size}")
        
        population = self._initialize_population()
        
        all_results = []
        best_score = -np.inf
        best_params = None
        convergence_curve = []
        history = []
        
        n_elite = max(1, int(self.population_size * self.elite_ratio))
        
        for generation in range(n_iterations):
            fitness = []
            for individual in population:
                try:
                    score = eval_func(individual)
                    fitness.append(score)
                    all_results.append((individual.copy(), score))
                    
                    if score > best_score:
                        best_score = score
                        best_params = individual.copy()
                except:
                    fitness.append(-np.inf)
            
            convergence_curve.append(best_score)
            
            sorted_indices = np.argsort(fitness)[::-1]
            elites = [population[i] for i in sorted_indices[:n_elite]]
            
            new_population = elites.copy()
            
            while len(new_population) < self.population_size:
                parent1, parent2 = self._select_parents(population, fitness)
                child = self._crossover(parent1, parent2)
                child = self._mutate(child)
                new_population.append(child)
            
            population = new_population
            
            history.append({
                'generation': generation + 1,
                'best_score': best_score,
                'avg_score': np.mean([f for f in fitness if f > -np.inf]),
                'best_params': best_params.copy() if best_params else None
            })
            
            if self.verbose and (generation + 1) % max(1, n_iterations // 10) == 0:
                avg_score = np.mean([f for f in fitness if f > -np.inf])
                print(f"   第 {generation+1} 代 | 最优: {best_score:.4f} | 平均: {avg_score:.4f}")
        
        all_results.sort(key=lambda x: -x[1])
        
        if self.verbose:
            print(f"\n✅ 遗传算法优化完成!")
            print(f"   最优参数: {best_params}")
            print(f"   最优得分: {best_score:.4f}")
        
        return OptimizationResult(
            best_params=best_params,
            best_score=best_score,
            all_results=all_results[:100],
            optimization_history=history,
            n_iterations=n_iterations,
            convergence_curve=convergence_curve
        )


class RandomSearchOptimizer(ParamOptimizer):
    """
    随机搜索优化器
    
    随机采样参数空间
    """
    
    def optimize(self, eval_func: Callable, n_iterations: int = 100) -> OptimizationResult:
        """
        执行随机搜索
        """
        if self.verbose:
            print(f"\n🎲 随机搜索: {n_iterations} 次迭代")
        
        all_results = []
        best_score = -np.inf
        best_params = None
        convergence_curve = []
        history = []
        
        for i in range(n_iterations):
            params = self._random_params()
            
            try:
                score = eval_func(params)
                all_results.append((params.copy(), score))
                
                if score > best_score:
                    best_score = score
                    best_params = params.copy()
                
                convergence_curve.append(best_score)
                history.append({
                    'iteration': i + 1,
                    'params': params.copy(),
                    'score': score,
                    'best_score': best_score
                })
                
            except Exception as e:
                convergence_curve.append(best_score)
        
        if self.verbose:
            print(f"\n✅ 随机搜索完成!")
            print(f"   最优参数: {best_params}")
            print(f"   最优得分: {best_score:.4f}")
        
        all_results.sort(key=lambda x: -x[1])
        
        return OptimizationResult(
            best_params=best_params,
            best_score=best_score,
            all_results=all_results,
            optimization_history=history,
            n_iterations=n_iterations,
            convergence_curve=convergence_curve
        )
