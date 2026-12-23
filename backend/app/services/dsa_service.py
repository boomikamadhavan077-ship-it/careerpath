import uuid
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.learning import DSAProgress, DSATopic
from app.schemas.learning import DSAProgressUpdateRequest
from app.services.activity_service import record_activity

DSA_SEED = [
    ("arrays", "Arrays", "Linear", "Contiguous memory block offering O(1) index access and cache locality.",
     "for i from 0 to n-1:\n  process(arr[i])",
     {"python": "arr = [4, 2, 7, 1]\nmax_val = max(arr)"},
     "Access O(1), Search O(n), Insert/Delete O(n)", "O(1) auxiliary",
     ["Find maximum subarray sum (Kadane's Algorithm)", "Rotate array by k steps"], 1),
    ("strings", "Strings", "Linear", "Immutable or mutable character sequences; key patterns include two-pointers and sliding window.",
     "left=0, right=len(s)-1\nwhile left < right: compare s[left], s[right]",
     {"python": "s = 'racecar'\nis_pal = s == s[::-1]"},
     "Traversal O(n), Pattern matching O(n+m) with KMP", "O(1) to O(n)",
     ["Longest substring without repeating characters", "Valid anagram"], 2),
    ("linked-lists", "Linked Lists", "Linear", "Nodes connected via pointers allowing O(1) head insertion without contiguous resizing.",
     "curr = head\nwhile curr != null: curr = curr.next",
     {"python": "class Node:\n  def __init__(self, val, nxt=None): self.val, self.next = val, nxt"},
     "Insert/Delete at head O(1), Search O(n)", "O(n) nodes",
     ["Reverse a linked list", "Detect cycle using slow/fast pointers"], 3),
    ("stacks", "Stacks", "Linear", "LIFO (Last-In, First-Out) structure used in recursion, undo history, and bracket matching.",
     "push(x): top += 1; arr[top] = x\npop(): val = arr[top]; top -= 1",
     {"python": "stack = []\nstack.append(10)\ntop = stack.pop()"},
     "Push O(1), Pop O(1), Peek O(1)", "O(n)",
     ["Valid parentheses", "Next greater element"], 4),
    ("queues", "Queues", "Linear", "FIFO (First-In, First-Out) structure essential for BFS, task scheduling, and buffering.",
     "enqueue(x): append to rear\ndequeue(): pop from front",
     {"python": "from collections import deque\nq = deque([1, 2])\nq.popleft()"},
     "Enqueue O(1), Dequeue O(1)", "O(n)",
     ["Implement queue using two stacks", "Sliding window maximum"], 5),
    ("searching", "Searching Algorithms", "Algorithms", "Linear search scans sequentially; Binary search halves a sorted search space each step.",
     "lo=0, hi=n-1\nwhile lo <= hi: mid=(lo+hi)//2; compare arr[mid] with target",
     {"python": "def bsearch(a, t):\n  l, r = 0, len(a)-1\n  while l <= r:\n    m = (l+r)//2\n    if a[m] == t: return m\n    if a[m] < t: l = m+1\n    else: r = m-1\n  return -1"},
     "Linear O(n), Binary O(log n)", "Iterative O(1)",
     ["First and last occurrence in sorted array", "Search in rotated sorted array"], 6),
    ("sorting", "Sorting Algorithms", "Algorithms", "Bubble/Insertion sort are simple O(n^2); Merge/Quick sort achieve O(n log n).",
     "for i in 0..n-1:\n  for j in 0..n-i-2:\n    if a[j] > a[j+1]: swap",
     {"python": "sorted_nums = sorted([5, 1, 4, 2, 8])"},
     "Bubble/Insertion O(n^2), Merge O(n log n)", "Bubble O(1), Merge O(n)",
     ["Merge intervals", "Sort colors (Dutch National Flag)"], 7),
    ("recursion", "Recursion", "Paradigm", "Function solving smaller subproblems until reaching a base case on the call stack.",
     "func f(n):\n  if n <= 1: return 1\n  return n * f(n - 1)",
     {"python": "def fact(n): return 1 if n <= 1 else n * fact(n - 1)"},
     "Depends on branching & depth (e.g. O(n) or O(2^n))", "O(depth) call stack",
     ["Generate subsets", "Tower of Hanoi"], 8),
    ("hashing", "Hashing", "Data Structures", "Maps keys to buckets via a hash function for average O(1) insert and lookup.",
     "idx = hash(key) % capacity",
     {"python": "freq = {}\nfor x in [1, 2, 1]: freq[x] = freq.get(x, 0) + 1"},
     "Average O(1), Worst O(n)", "O(n)",
     ["Group anagrams", "Subarray sum equals K"], 9),
    ("trees", "Trees", "Hierarchical", "Acyclic connected hierarchy; BSTs keep left < root < right for fast ordered lookup.",
     "inorder(node): inorder(left); visit(node); inorder(right)",
     {"python": "def inorder(root):\n  if root: inorder(root.left); print(root.val); inorder(root.right)"},
     "BST Search/Insert Average O(log n), Traversal O(n)", "O(h) stack",
     ["Level order traversal (BFS)", "Lowest common ancestor"], 10),
    ("heaps", "Heaps", "Hierarchical", "Complete binary tree maintaining min/max priority at the root.",
     "heappush(h, x); min_val = heappop(h)",
     {"python": "import heapq\nh = [5, 1, 3]; heapq.heapify(h); print(heapq.heappop(h))"},
     "Peek O(1), Push/Pop O(log n)", "O(n)",
     ["Kth largest element", "Merge K sorted lists"], 11),
    ("graphs", "Graphs", "Networks", "Vertices and edges modeled via adjacency lists; traversed with BFS (shortest path) and DFS.",
     "bfs(start): queue=[start]; visited={start}; while q: pop and visit neighbors",
     {"python": "adj = {0: [1, 2], 1: [2], 2: []}\n# BFS uses deque"},
     "BFS/DFS O(V + E)", "O(V)",
     ["Number of islands", "Course schedule (topological sort)"], 12),
    ("dynamic-programming", "Dynamic Programming", "Paradigm", "Caches overlapping subproblem results (memoization or bottom-up tabulation).",
     "dp[0]=0; dp[1]=1\nfor i in 2..n: dp[i] = dp[i-1] + dp[i-2]",
     {"python": "dp = [0, 1]\nfor i in range(2, 10): dp.append(dp[-1] + dp[-2])"},
     "O(states * transition)", "O(states) or optimized O(1)",
     ["Climbing stairs", "0/1 Knapsack", "Longest common subsequence"], 13),
]


def ensure_dsa_seeded(db: Session) -> None:
    if db.query(DSATopic).count() > 0:
        return
    for slug, title, cat, expl, pseudo, code, tc, sc, pq, order in DSA_SEED:
        db.add(
            DSATopic(
                slug=slug,
                title=title,
                category=cat,
                concept_explanation=expl,
                pseudocode=pseudo,
                code_examples=code,
                time_complexity=tc,
                space_complexity=sc,
                practice_questions=pq,
                order_index=order,
            )
        )
    db.commit()


def update_dsa_progress(
    db: Session,
    user_id: uuid.UUID,
    topic_id: uuid.UUID,
    payload: DSAProgressUpdateRequest,
) -> DSAProgress:
    ensure_dsa_seeded(db)
    topic = db.query(DSATopic).filter(DSATopic.id == topic_id).first()
    if not topic:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="DSA topic not found.")

    progress = (
        db.query(DSAProgress)
        .filter(DSAProgress.user_id == user_id, DSAProgress.topic_id == topic_id)
        .first()
    )
    if not progress:
        progress = DSAProgress(user_id=user_id, topic_id=topic_id)
        db.add(progress)

    progress.status = payload.status
    progress.notes = payload.notes.strip()
    db.commit()
    db.refresh(progress)

    if payload.status in ("in_progress", "completed"):
        record_activity(
            db,
            user_id=user_id,
            module="dsa",
            action=f"DSA {topic.title}: {payload.status}",
            reference_id=topic.id,
            score=100 if payload.status == "completed" else 50,
            duration_seconds=300,
        )
    return progress
