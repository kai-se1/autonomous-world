"""Deterministic four-neighbour A*."""
import heapq


def astar(world, start, goal):
    if not world.walkable(goal):
        return None
    queue = [(0, start)]
    costs = {start: 0}
    parents = {}
    while queue:
        _, current = heapq.heappop(queue)
        if current == goal:
            path = []
            while current != start:
                path.append(current)
                current = parents[current]
            return path[::-1]
        for nxt in world.neighbours(current):
            cost = costs[current] + 1
            if cost < costs.get(nxt, float('inf')):
                costs[nxt] = cost
                parents[nxt] = current
                h = abs(nxt[0] - goal[0]) + abs(nxt[1] - goal[1])
                heapq.heappush(queue, (cost + h, nxt))
    return None
