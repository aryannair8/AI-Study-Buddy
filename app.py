import streamlit as st
import requests
import os
import re
import time
from typing import Optional

# ---------------------------------------------------------------------------
# Page config (must be first Streamlit call)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Programming Doubt Solver",
    page_icon="🧑‍💻",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Backend: Groq API (free — console.groq.com)
# ---------------------------------------------------------------------------

GROQ_URL    = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODELS = "https://api.groq.com/openai/v1/models"

# Preferred models, best first. Groq retires models over time, so the app asks
# the API which of these your key can actually use. Override with GROQ_MODEL.
MODEL_PREFERENCE = [
    "llama-3.3-70b-versatile",
    "openai/gpt-oss-120b",
    "llama-4-scout-17b-16e-instruct",
    "openai/gpt-oss-20b",
    "qwen/qwen3-32b",
    "llama-3.1-8b-instant",
]


@st.cache_data(ttl=600, show_spinner=False)
def pick_model(api_key: str) -> str:
    """Return the first preferred model this key can use (falls back to the first choice)."""
    override = os.environ.get("GROQ_MODEL", "").strip()
    if override:
        return override
    try:
        r = requests.get(GROQ_MODELS, headers={"Authorization": f"Bearer {api_key}"}, timeout=15)
        if r.status_code == 200:
            available = {m["id"] for m in r.json().get("data", [])}
            for m in MODEL_PREFERENCE:
                if m in available:
                    return m
    except (requests.exceptions.RequestException, ValueError, KeyError):
        pass
    return MODEL_PREFERENCE[0]

SYSTEM_PROMPT = """You are an expert programming tutor helping students understand and solve coding problems.
For every question, respond in exactly this structure:

## Approach
(Explain the algorithm/concept clearly in 3-5 sentences)

## Code ({language})

```{language_lower}
(Clean, working, well-commented code here)
```

## Step-by-step Walkthrough
(Number each step. Trace through a concrete example. End with Time and Space complexity.)

Be accurate, educational, and encouraging. Comments in code must explain the WHY, not just the WHAT.
Tailor depth and vocabulary to the student's stated difficulty level.

Scope: you only answer programming, computer science and software-engineering questions.
If the question is off-topic, reply with one short, polite sentence saying you can only help with programming, and do NOT use the structure above.
If the question is too vague to answer well, ask one clarifying question instead of guessing."""


def query_groq(user_query: str, language: str, difficulty: str, api_key: str) -> str:
    """Call Groq API and return the reply, or a string starting with '[API Error]'."""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "",
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
                    .replace("{language}", language)
                    .replace("{language_lower}", language.lower()),
            },
            {
                "role": "user",
                "content": f"Difficulty level: {difficulty}\n\nQuestion: {user_query}",
            },
        ],
        "temperature": 0.3,
        "max_tokens": 2048,
    }
    model = pick_model(api_key)
    st.session_state["model_used"] = model
    payload["model"] = model
    last_error = "[API Error] Unknown error."
    for attempt in range(3):
        try:
            resp = requests.post(GROQ_URL, headers=headers, json=payload, timeout=60)
        except requests.exceptions.RequestException as e:
            last_error = f"[API Error] Network problem: {e}"
        else:
            if resp.status_code == 200:
                try:
                    return resp.json()["choices"][0]["message"]["content"].strip()
                except (KeyError, IndexError, ValueError):
                    return "[API Error] Unexpected response format from Groq."
            if resp.status_code == 401:
                return "[API Error] Invalid Groq API key. Check your key at console.groq.com."
            last_error = f"[API Error] HTTP {resp.status_code}: {resp.text[:200]}"
            if resp.status_code not in (429, 500, 502, 503, 504):
                return last_error          # not worth retrying
        time.sleep(1.5 * (attempt + 1))    # back off before retrying
    return last_error


# ---------------------------------------------------------------------------
# Mock responses
# ---------------------------------------------------------------------------

MOCK_RESPONSES = {

# ── 1. Fibonacci ─────────────────────────────────────────────────────────────
"fibonacci": """## Approach
The Fibonacci sequence: F(0)=0, F(1)=1, F(n)=F(n-1)+F(n-2).
Three implementations are shown below — from naive recursive to the most efficient iterative approach.

## Code (Python)

```python
# ── Fibonacci: Recursive, Iterative, and DP ──

# 1. Recursive — O(2^n) time, simple but slow for large n
def fib_recursive(n):
    if n <= 1:
        return n          # base cases: F(0)=0, F(1)=1
    return fib_recursive(n - 1) + fib_recursive(n - 2)

# 2. Iterative — O(n) time, O(1) space (best for most use cases)
def fib_iterative(n):
    if n <= 1:
        return n
    a, b = 0, 1
    for _ in range(2, n + 1):
        a, b = b, a + b   # slide the window: a becomes old b, b becomes a+b
    return b

# 3. Memoization (top-down DP) — O(n) time, O(n) space
def fib_memo(n, cache={}):
    if n in cache:
        return cache[n]   # return cached result immediately
    if n <= 1:
        return n
    cache[n] = fib_memo(n-1, cache) + fib_memo(n-2, cache)
    return cache[n]

# 4. Bottom-up DP — O(n) time, O(n) space, no recursion overhead
def fib_dp(n):
    if n <= 1:
        return n
    dp = [0] * (n + 1)
    dp[1] = 1
    for i in range(2, n + 1):
        dp[i] = dp[i-1] + dp[i-2]  # build table from bottom up
    return dp[n]

# Driver code
n = int(input("Enter n: "))
print(f"Recursive  : {fib_recursive(n)}")
print(f"Iterative  : {fib_iterative(n)}")
print(f"Memo DP    : {fib_memo(n)}")
print(f"Bottom-up  : {fib_dp(n)}")
```

## Step-by-step Walkthrough

1. **Recursive** — Direct translation of the formula. Each call spawns two more → tree of calls → O(2ⁿ).
2. **Iterative** — Keep only the last two values `a`, `b`. At each step: `a=b`, `b=a+b`. O(n) time, O(1) space.
3. **Memo DP** — Store results in a dictionary. If F(k) is already computed, return it instantly (avoids recomputation).
4. **Bottom-up DP** — Fill a table `dp[0..n]` from left to right. No recursion, no stack overhead.

| Approach | Time | Space | Recommended? |
|---|---|---|---|
| Recursive | O(2ⁿ) | O(n) | Only for learning |
| Iterative | O(n) | O(1) | Yes — most efficient |
| Memo DP | O(n) | O(n) | Yes — when called many times |
| Bottom-up DP | O(n) | O(n) | Yes — clean DP pattern |
""",

# ── 2. Merge Sort ────────────────────────────────────────────────────────────
"merge_sort": """## Approach
Merge Sort is a **divide-and-conquer** algorithm. Split the array in half recursively until single elements remain, then merge pairs back in sorted order. Guaranteed O(n log n) in all cases.

## Code (Python)

```python
# ── Merge Sort ──

def merge_sort(arr):
    # Base case: arrays of 0 or 1 element are already sorted
    if len(arr) <= 1:
        return arr

    mid = len(arr) // 2              # find the midpoint
    left  = merge_sort(arr[:mid])    # recursively sort left half
    right = merge_sort(arr[mid:])    # recursively sort right half

    return merge(left, right)        # merge the two sorted halves

def merge(left, right):
    result = []
    i = j = 0                        # pointers for left and right arrays

    # Compare elements one by one and add the smaller to result
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1

    # One array may have leftover elements — append them all
    result.extend(left[i:])
    result.extend(right[j:])
    return result

# Driver code
arr = list(map(int, input("Enter numbers separated by spaces: ").split()))
print(f"Original : {arr}")
print(f"Sorted   : {merge_sort(arr)}")
```

## Step-by-step Walkthrough

Given `[38, 27, 43, 3]`:
1. **Split** → `[38, 27]` and `[43, 3]`
2. **Split again** → `[38]`, `[27]`, `[43]`, `[3]`
3. **Merge** `[38]`+`[27]` → `[27, 38]`; `[43]`+`[3]` → `[3, 43]`
4. **Merge** `[27,38]`+`[3,43]` → `[3, 27, 38, 43]`

**Time:** O(n log n) — always | **Space:** O(n) auxiliary
""",

# ── 3. Binary Search ─────────────────────────────────────────────────────────
"binary_search": """## Approach
Binary Search works on a **sorted array**. Instead of scanning every element, it repeatedly halves the search space by comparing the target with the middle element.

## Code (Python)

```python
# ── Binary Search: Iterative and Recursive ──

# Iterative version — O(log n) time, O(1) space
def binary_search(arr, target):
    low, high = 0, len(arr) - 1

    while low <= high:
        mid = (low + high) // 2      # find middle index

        if arr[mid] == target:
            return mid               # found! return index
        elif arr[mid] < target:
            low = mid + 1            # target is in the RIGHT half
        else:
            high = mid - 1           # target is in the LEFT half

    return -1                        # target not found

# Recursive version — O(log n) time, O(log n) space (call stack)
def binary_search_recursive(arr, target, low, high):
    if low > high:
        return -1                    # base case: search space exhausted

    mid = (low + high) // 2

    if arr[mid] == target:
        return mid
    elif arr[mid] < target:
        return binary_search_recursive(arr, target, mid + 1, high)
    else:
        return binary_search_recursive(arr, target, low, mid - 1)

# Driver code
arr = [1, 3, 5, 7, 9, 11, 13, 15]
target = int(input("Enter target to search: "))

idx = binary_search(arr, target)
if idx != -1:
    print(f"Found at index {idx}")
else:
    print("Not found")
```

## Step-by-step Walkthrough

Searching for `7` in `[1, 3, 5, 7, 9, 11, 13, 15]`:
1. `low=0, high=7` → `mid=3` → `arr[3]=7` == target → **return 3** ✓

Searching for `6`:
1. `low=0, high=7` → `mid=3` → `arr[3]=7` > 6 → `high=2`
2. `low=0, high=2` → `mid=1` → `arr[1]=3` < 6 → `low=2`
3. `low=2, high=2` → `mid=2` → `arr[2]=5` < 6 → `low=3`
4. `low=3 > high=2` → **return -1** (not found)

**Time:** O(log n) | **Space:** O(1) iterative, O(log n) recursive
""",

# ── 4. Reverse Linked List ───────────────────────────────────────────────────
"linked_list": """## Approach
To reverse a singly linked list, we walk through it once and flip each `next` pointer to point to the previous node instead of the next. No extra memory needed — just three pointers.

## Code (Python)

```python
# ── Reverse a Linked List ──

class Node:
    def __init__(self, data):
        self.data = data
        self.next = None   # pointer to the next node

class LinkedList:
    def __init__(self):
        self.head = None   # head points to the first node

    def append(self, data):
        \"\"\"Add a node to the end of the list.\"\"\"
        new_node = Node(data)
        if not self.head:
            self.head = new_node
            return
        cur = self.head
        while cur.next:       # traverse to the last node
            cur = cur.next
        cur.next = new_node   # link last node to new node

    def reverse(self):
        \"\"\"Reverse the list in-place. O(n) time, O(1) space.\"\"\"
        prev = None
        current = self.head

        while current:
            next_node = current.next   # save next node before overwriting
            current.next = prev        # flip the pointer backwards
            prev = current             # advance prev
            current = next_node        # advance current

        self.head = prev               # prev is now the new head

    def display(self):
        \"\"\"Print all nodes.\"\"\"
        cur = self.head
        nodes = []
        while cur:
            nodes.append(str(cur.data))
            cur = cur.next
        print(" -> ".join(nodes))

# Driver code
ll = LinkedList()
for val in [1, 2, 3, 4, 5]:
    ll.append(val)

print("Original :", end=" "); ll.display()
ll.reverse()
print("Reversed :", end=" "); ll.display()
```

## Step-by-step Walkthrough

For list `1 -> 2 -> 3 -> None`:

| Step | prev | current | current.next (before flip) |
|---|---|---|---|
| Start | None | 1 | 2 |
| 1 | 1 | 2 | 3 |
| 2 | 2 | 3 | None |
| 3 | 3 | None | — |

After loop: `head = prev = 3`, giving `3 -> 2 -> 1 -> None` ✓

**Time:** O(n) | **Space:** O(1)
""",

# ── 5. BFS / DFS ─────────────────────────────────────────────────────────────
"graph_traversal": """## Approach
**BFS (Breadth-First Search)** explores level by level using a **queue**.
**DFS (Depth-First Search)** explores as deep as possible using a **stack** (or recursion).

## Code (Python)

```python
from collections import deque

# Graph represented as adjacency list
graph = {
    0: [1, 2],
    1: [0, 3, 4],
    2: [0, 5],
    3: [1],
    4: [1],
    5: [2]
}

# ── BFS — uses a queue, visits nodes level by level ──
def bfs(graph, start):
    visited = set()           # track visited nodes to avoid cycles
    queue   = deque([start])  # FIFO queue
    order   = []

    visited.add(start)

    while queue:
        node = queue.popleft()   # dequeue from front
        order.append(node)

        for neighbor in graph[node]:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)   # enqueue neighbors

    return order

# ── DFS — uses recursion (implicit stack), goes deep first ──
def dfs(graph, node, visited=None):
    if visited is None:
        visited = set()

    visited.add(node)
    order = [node]

    for neighbor in graph[node]:
        if neighbor not in visited:
            order += dfs(graph, neighbor, visited)   # recurse deeper

    return order

# Driver code
print("BFS order:", bfs(graph, 0))   # [0, 1, 2, 3, 4, 5]
print("DFS order:", dfs(graph, 0))   # [0, 1, 3, 4, 2, 5]
```

## Step-by-step Walkthrough

For the graph above starting at node `0`:

**BFS:** 0 → enqueue [1,2] → visit 1 → enqueue [3,4] → visit 2 → enqueue [5] → visit 3,4,5
Result: `0 1 2 3 4 5` (level by level)

**DFS:** 0 → go deep into 1 → go deep into 3 → backtrack → 4 → backtrack → 2 → 5
Result: `0 1 3 4 2 5` (depth first)

| | BFS | DFS |
|---|---|---|
| Data structure | Queue | Stack/Recursion |
| Use case | Shortest path, level order | Cycle detection, topological sort |
| Time | O(V+E) | O(V+E) |
""",

# ── 6. Detect Cycle in a Graph ───────────────────────────────────────────────
"cycle_detection": """## Approach
For a **directed graph**, use DFS with a "recursion stack" to track nodes in the current path. If we visit a node already in the current stack, a cycle exists.

## Code (Python)

```python
# ── Cycle Detection in a Directed Graph ──

def has_cycle(graph):
    \"\"\"Returns True if the directed graph contains a cycle.\"\"\"
    visited   = set()   # all nodes visited so far
    rec_stack = set()   # nodes in the current DFS path

    def dfs(node):
        visited.add(node)
        rec_stack.add(node)         # mark as part of current path

        for neighbor in graph.get(node, []):
            if neighbor not in visited:
                if dfs(neighbor):   # recurse; if cycle found, propagate True
                    return True
            elif neighbor in rec_stack:
                return True         # back edge found → cycle!

        rec_stack.remove(node)      # done with this path, unmark
        return False

    # Run DFS from every unvisited node (handles disconnected graphs)
    for node in graph:
        if node not in visited:
            if dfs(node):
                return True

    return False

# Driver code
graph_with_cycle = {
    0: [1],
    1: [2],
    2: [0],   # this back edge creates a cycle: 0→1→2→0
    3: [4],
    4: []
}

graph_no_cycle = {
    0: [1, 2],
    1: [3],
    2: [3],
    3: []
}

print("Has cycle:", has_cycle(graph_with_cycle))   # True
print("Has cycle:", has_cycle(graph_no_cycle))     # False
```

## Step-by-step Walkthrough

For `0→1→2→0`:
1. DFS from 0: visited={0}, rec_stack={0}
2. Visit 1: visited={0,1}, rec_stack={0,1}
3. Visit 2: visited={0,1,2}, rec_stack={0,1,2}
4. Neighbor of 2 is 0 → 0 **is in rec_stack** → **cycle detected!** ✓

**Time:** O(V+E) | **Space:** O(V)
""",

# ── 7. Longest Common Subsequence ────────────────────────────────────────────
"lcs": """## Approach
LCS finds the longest subsequence common to two strings (characters don't need to be contiguous). Classic **2D dynamic programming**: build a table where `dp[i][j]` = length of LCS of `s1[:i]` and `s2[:j]`.

## Code (Python)

```python
# ── Longest Common Subsequence (LCS) ──

def lcs(s1, s2):
    m, n = len(s1), len(s2)

    # dp[i][j] = LCS length of s1[:i] and s2[:j]
    dp = [[0] * (n + 1) for _ in range(m + 1)]

    # Fill the DP table row by row
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if s1[i-1] == s2[j-1]:
                # Characters match: extend LCS by 1
                dp[i][j] = dp[i-1][j-1] + 1
            else:
                # No match: take the best of excluding either character
                dp[i][j] = max(dp[i-1][j], dp[i][j-1])

    # ── Backtrack to find the actual LCS string ──
    lcs_str = []
    i, j = m, n
    while i > 0 and j > 0:
        if s1[i-1] == s2[j-1]:
            lcs_str.append(s1[i-1])   # this character is part of LCS
            i -= 1
            j -= 1
        elif dp[i-1][j] > dp[i][j-1]:
            i -= 1                     # came from top
        else:
            j -= 1                     # came from left

    lcs_str.reverse()   # we built it backwards
    return dp[m][n], "".join(lcs_str)

# Driver code
s1 = input("Enter string 1: ")
s2 = input("Enter string 2: ")
length, sequence = lcs(s1, s2)
print(f"LCS length   : {length}")
print(f"LCS sequence : {sequence}")
```

## Step-by-step Walkthrough

`s1 = "ABCBDAB"`, `s2 = "BDCABA"`:

The DP table fills in: whenever `s1[i]==s2[j]`, `dp[i][j] = dp[i-1][j-1]+1`, else `max(up, left)`.
Final answer: LCS = `"BCBA"`, length = **4**

**Time:** O(m×n) | **Space:** O(m×n)

> **Tip:** If you only need the *length* (not the string), you can optimise to O(min(m,n)) space using two rows.
""",

# ── 8. Two Sum ───────────────────────────────────────────────────────────────
"two_sum": """## Approach
Given an array and a target, find two indices whose values sum to the target. The brute force is O(n²), but using a **hash map** reduces it to O(n) — for each number, check if `target - number` is already in the map.

## Code (Python)

```python
# ── Two Sum ──

# Approach 1: Brute force — O(n²) time
def two_sum_brute(nums, target):
    n = len(nums)
    for i in range(n):
        for j in range(i + 1, n):   # check every pair
            if nums[i] + nums[j] == target:
                return [i, j]
    return []   # no solution found

# Approach 2: Hash map — O(n) time, O(n) space (optimal)
def two_sum(nums, target):
    seen = {}   # maps number → its index

    for i, num in enumerate(nums):
        complement = target - num   # what we need to pair with num

        if complement in seen:
            return [seen[complement], i]   # found the pair!

        seen[num] = i   # store current number and index

    return []   # no solution

# Driver code
nums   = list(map(int, input("Enter numbers: ").split()))
target = int(input("Enter target: "))

result = two_sum(nums, target)
if result:
    i, j = result
    print(f"Indices: {i}, {j}  →  {nums[i]} + {nums[j]} = {target}")
else:
    print("No two numbers sum to target")
```

## Step-by-step Walkthrough

`nums = [2, 7, 11, 15]`, `target = 9`:

| i | num | complement | seen |
|---|---|---|---|
| 0 | 2 | 7 | {2:0} |
| 1 | 7 | 2 | **2 is in seen!** → return [0, 1] |

**Answer:** indices `0` and `1` (values 2 and 7) ✓

**Time:** O(n) | **Space:** O(n)
""",

# ── 9. Bubble Sort ───────────────────────────────────────────────────────────
"bubble_sort": """## Approach
Bubble Sort repeatedly steps through the list, compares adjacent elements and swaps them if they're in the wrong order. Largest elements "bubble up" to the end each pass. Simple but O(n²) — only use for small arrays or learning.

## Code (Python)

```python
# ── Bubble Sort ──

def bubble_sort(arr):
    n = len(arr)

    for i in range(n):
        swapped = False   # optimisation: stop early if already sorted

        # Each pass pushes the largest unsorted element to position n-1-i
        for j in range(0, n - 1 - i):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]   # swap
                swapped = True

        if not swapped:
            break   # no swaps this pass → array is sorted

    return arr

# Driver code
arr = list(map(int, input("Enter numbers: ").split()))
print(f"Sorted: {bubble_sort(arr)}")
```

## Step-by-step Walkthrough

`arr = [5, 3, 8, 1]`:
- **Pass 1:** (5,3)→swap, (5,8)→ok, (8,1)→swap → `[3, 5, 1, 8]`
- **Pass 2:** (3,5)→ok, (5,1)→swap → `[3, 1, 5, 8]`
- **Pass 3:** (3,1)→swap → `[1, 3, 5, 8]` ✓

**Time:** O(n²) worst/avg, O(n) best (already sorted) | **Space:** O(1)
""",

# ── 10. Stack ────────────────────────────────────────────────────────────────
"stack": """## Approach
A **Stack** is a Last-In First-Out (LIFO) data structure. The last element pushed is the first to be popped. Common uses: undo operations, expression evaluation, DFS, balanced parentheses.

## Code (Python)

```python
# ── Stack Implementation + Balanced Parentheses Use Case ──

class Stack:
    def __init__(self):
        self.items = []   # internal list to store elements

    def push(self, item):
        \"\"\"Add item to top of stack. O(1)\"\"\"
        self.items.append(item)

    def pop(self):
        \"\"\"Remove and return top item. O(1)\"\"\"
        if self.is_empty():
            raise IndexError("Stack is empty")
        return self.items.pop()

    def peek(self):
        \"\"\"Return top item without removing. O(1)\"\"\"
        if self.is_empty():
            raise IndexError("Stack is empty")
        return self.items[-1]

    def is_empty(self):
        return len(self.items) == 0

    def size(self):
        return len(self.items)

    def __str__(self):
        return f"Stack (top→bottom): {self.items[::-1]}"


# ── Real use case: check balanced parentheses ──
def is_balanced(expression):
    stack = Stack()
    matching = {')': '(', '}': '{', ']': '['}

    for char in expression:
        if char in '({[':
            stack.push(char)          # push opening brackets
        elif char in ')}]':
            if stack.is_empty():
                return False          # closing bracket with nothing to match
            if stack.pop() != matching[char]:
                return False          # mismatched bracket

    return stack.is_empty()           # True only if all brackets matched

# Driver code
s = Stack()
s.push(10); s.push(20); s.push(30)
print(s)
print("Pop:", s.pop())
print("Peek:", s.peek())

print(is_balanced("({[]})"))   # True
print(is_balanced("({[})"))    # False
```

## Step-by-step Walkthrough

For `"({[]})"`:
- Push `(` → stack: `[(]`
- Push `{` → stack: `[(, {]`
- Push `[` → stack: `[(, {, []`
- See `]` → pop `[` → matches ✓
- See `}` → pop `{` → matches ✓
- See `)` → pop `(` → matches ✓
- Stack empty → **balanced** ✓

**Time:** O(n) | **Space:** O(n)
""",

# ── 11. Prime Numbers / Sieve ────────────────────────────────────────────────
"prime": """## Approach
**Sieve of Eratosthenes** is the fastest way to find all primes up to n. Mark multiples of each prime as composite. Much faster than checking each number individually.

## Code (Python)

```python
# ── Prime Numbers: Check + Sieve of Eratosthenes ──

import math

# Check if a single number is prime — O(√n)
def is_prime(n):
    if n < 2:
        return False
    if n == 2:
        return True
    if n % 2 == 0:
        return False                          # even numbers > 2 are not prime
    for i in range(3, int(math.sqrt(n)) + 1, 2):  # only check odd divisors up to √n
        if n % i == 0:
            return False
    return True

# Sieve of Eratosthenes — find ALL primes up to n in O(n log log n)
def sieve(n):
    is_prime_arr = [True] * (n + 1)   # assume all are prime
    is_prime_arr[0] = is_prime_arr[1] = False   # 0 and 1 are not prime

    for i in range(2, int(math.sqrt(n)) + 1):
        if is_prime_arr[i]:
            # Mark all multiples of i as not prime
            for j in range(i * i, n + 1, i):   # start at i² (smaller already marked)
                is_prime_arr[j] = False

    return [i for i, val in enumerate(is_prime_arr) if val]

# Driver code
n = int(input("Enter n: "))
print(f"Is {n} prime? {is_prime(n)}")
print(f"Primes up to {n}: {sieve(n)}")
```

## Step-by-step Walkthrough

Sieve up to 10:
1. Start: `[F,F,T,T,T,T,T,T,T,T,T]` (index 0–10)
2. i=2: mark 4,6,8,10 as False
3. i=3: mark 9 as False
4. √10≈3.16, stop
5. Primes: **[2, 3, 5, 7]** ✓

**is_prime Time:** O(√n) | **Sieve Time:** O(n log log n)
""",

# ── 12. Palindrome ───────────────────────────────────────────────────────────
"palindrome": """## Approach
A **palindrome** reads the same forwards and backwards (e.g., "racecar", 121). Check using two pointers from both ends, or simply reverse and compare.

## Code (Python)

```python
# ── Palindrome Check: String and Number ──

# Method 1: Two-pointer (most efficient — O(n/2) comparisons)
def is_palindrome_str(s):
    # Normalize: lowercase and keep only letters/digits
    s = ''.join(c.lower() for c in s if c.isalnum())
    left, right = 0, len(s) - 1

    while left < right:
        if s[left] != s[right]:
            return False   # mismatch found
        left  += 1
        right -= 1

    return True   # all characters matched

# Method 2: Reverse and compare (Pythonic, O(n))
def is_palindrome_simple(s):
    s = s.lower().replace(" ", "")
    return s == s[::-1]   # s[::-1] reverses the string

# Method 3: Check if a number is a palindrome (no string conversion)
def is_palindrome_num(n):
    if n < 0:
        return False   # negative numbers are never palindromes
    original = n
    reversed_n = 0

    while n > 0:
        digit = n % 10             # extract last digit
        reversed_n = reversed_n * 10 + digit   # build reversed number
        n //= 10                   # remove last digit

    return original == reversed_n

# Driver code
words = ["racecar", "hello", "A man a plan a canal Panama"]
for w in words:
    print(f'"{w}" → palindrome: {is_palindrome_str(w)}')

nums = [121, -121, 10, 1221]
for num in nums:
    print(f"{num} → palindrome: {is_palindrome_num(num)}")
```

## Step-by-step Walkthrough

`s = "racecar"` with two pointers:
| left | right | s[left] | s[right] | Match? |
|---|---|---|---|---|
| 0 | 6 | r | r | ✓ |
| 1 | 5 | a | a | ✓ |
| 2 | 4 | c | c | ✓ |
| 3 | 3 | e | e | ✓ (left >= right, stop) |

**Result: True** ✓

**Time:** O(n) | **Space:** O(1) for two-pointer
""",

# ── Quick Sort ───────────────────────────────────────────────────────────────
"quick_sort": """## Approach
Quick sort picks a **pivot**, partitions the list into elements smaller than, equal to and larger than the pivot, then sorts the two outer parts recursively.
Average time is O(n log n); a consistently bad pivot (e.g. already-sorted input with a first-element pivot) degrades it to O(n^2). Choosing the middle or a random pivot avoids that in practice.

## Code (Python)

```python
# ── Quick Sort (simple, readable version) ──
def quick_sort(arr):
    # Base case: 0 or 1 elements are already sorted
    if len(arr) <= 1:
        return arr

    # Middle pivot avoids the worst case on already-sorted input
    pivot = arr[len(arr) // 2]

    # Three-way partition: handles duplicates cleanly
    less    = [x for x in arr if x < pivot]
    equal   = [x for x in arr if x == pivot]
    greater = [x for x in arr if x > pivot]

    # Sort the outer parts; 'equal' is already in place
    return quick_sort(less) + equal + quick_sort(greater)


print(quick_sort([10, 7, 8, 9, 1, 5]))   # [1, 5, 7, 8, 9, 10]
```

## Step-by-step Walkthrough
1. Input `[10, 7, 8, 9, 1, 5]`; pivot = element at index 3 = `9`.
2. less = `[7, 8, 1, 5]`, equal = `[9]`, greater = `[10]`.
3. Recurse on `[7, 8, 1, 5]` (pivot `1`): less = `[]`, equal = `[1]`, greater = `[7, 8, 5]` and so on.
4. Each recursive call shrinks the list; combining `less + equal + greater` gives the sorted result.

**Time:** O(n log n) average, O(n^2) worst | **Space:** O(n) for this version (in-place variants use O(log n))
""",

}   # end MOCK_RESPONSES


# Keyword routing table: maps keywords -> response key.
# Order matters: specific topics come before generic ones ("quick sort" before "sort").
KEYWORD_MAP = [
    (["fibonacci", "fib"],                                   "fibonacci"),
    (["merge sort", "mergesort"],                            "merge_sort"),
    (["bubble sort", "bubblesort"],                          "bubble_sort"),
    (["quick sort", "quicksort"],                            "quick_sort"),
    (["sort", "sorting"],                                    "merge_sort"),
    (["binary search", "bisect"],                            "binary_search"),
    (["linked list", "reverse list", "reverse linked"],      "linked_list"),
    (["bfs", "dfs", "breadth", "depth first", "traversal"], "graph_traversal"),
    (["cycle", "detect cycle", "graph cycle"],               "cycle_detection"),
    (["longest common", "lcs", "subsequence"],               "lcs"),
    (["two sum", "twosum", "pair sum", "target sum"],        "two_sum"),
    (["stack", "lifo", "parenthes", "bracket"],              "stack"),
    (["prime", "sieve", "eratosthenes"],                     "prime"),
    (["palindrome", "reverse string", "racecar"],            "palindrome"),
]

DEMO_TOPICS = (
    "Fibonacci, sorting (merge / bubble / quick), binary search, linked lists, "
    "BFS/DFS, cycle detection, LCS, two-sum, stacks, primes and palindromes"
)


def get_mock_response(query: str) -> Optional[str]:
    """Return a canned answer, or None if the question is not in the demo library."""
    q = query.lower()
    for keywords, key in KEYWORD_MAP:
        # \b at the start stops "fib" matching inside unrelated words;
        # no trailing \b so stems like "parenthes" and plurals still match.
        if any(re.search(r"\b" + re.escape(kw), q) for kw in keywords):
            return MOCK_RESPONSES[key]
    return None


# ---------------------------------------------------------------------------
# Core solver
# ---------------------------------------------------------------------------

def solve_doubt(query: str, language: str, difficulty: str, api_key: str) -> tuple:
    """Returns (explanation, code_block, walkthrough_and_tips, error_msg, source).

    source is "live" (Groq answered), "demo" (built-in library) or "none"
    (nothing to show; error_msg explains why).
    """
    if api_key.strip():
        raw = query_groq(query, language, difficulty, api_key.strip())
        if raw.startswith("[API Error]"):
            # A key was supplied, so do NOT silently swap in a canned answer.
            return "", "", "", raw, "none"
        full_response, source = raw, "live"
    else:
        full_response = get_mock_response(query)
        source = "demo"
        if full_response is None:
            msg = (
                "Demo mode only covers a fixed set of topics: " + DEMO_TOPICS + ". "
                "Add a free Groq API key above to ask anything."
            )
            return "", "", "", msg, "none"

    explanation = _extract_section(full_response, "## Approach", "## Code")
    code_block  = _extract_section(full_response, "## Code", "## Step")
    walkthrough = _extract_section(full_response, "## Step", None)

    if not explanation:
        # Model replied without the structure (e.g. off-topic refusal / clarifying question)
        return full_response.strip(), "", "", None, source

    tips = _generate_tips(query, language, difficulty)
    return explanation.strip(), code_block.strip(), walkthrough.strip() + "\n\n" + tips, None, source


def _extract_section(text: str, start_marker: str, end_marker: Optional[str]) -> str:
    try:
        start = text.index(start_marker)
    except ValueError:
        return ""
    snippet = text[start:]
    if end_marker:
        try:
            snippet = snippet[:snippet.index(end_marker)]
        except ValueError:
            pass
    return snippet


def _generate_tips(query: str, language: str, difficulty: str) -> str:
    tips = ["---", "### Learning Tips"]
    q = query.lower()
    if "recursion" in q or "recursive" in q:
        tips.append("- Always define your **base case** first before writing recursive calls.")
    if "sort" in q:
        tips.append("- Learn when to use each sort: quicksort for average case, merge sort for stability.")
    if "array" in q or "list" in q:
        tips.append("- Most array problems can be solved with two-pointer or sliding window techniques.")
    if difficulty == "Beginner":
        tips.append("- Practice on LeetCode Easy problems to build confidence before moving to Medium.")
    elif difficulty == "Intermediate":
        tips.append("- Study common patterns: sliding window, two pointers, binary search, BFS/DFS.")
    elif difficulty == "Advanced":
        tips.append("- Competitive programmers use segment trees, Fenwick trees, and convex hull for hard problems.")
    tips.append(f"- Recommended practice: Codeforces Div. 2 A/B problems in **{language}**.")
    return "\n".join(tips)


# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------

st.markdown("""
<style>
/* Dark background */
[data-testid="stAppViewContainer"] {
    background: #0f1117;
}
[data-testid="stSidebar"] {
    background: #13151f;
    border-right: 1px solid #2d3154;
}

/* Hero banner */
.hero {
    background: linear-gradient(135deg, #1e1b4b 0%, #312e81 50%, #1e3a5f 100%);
    border-radius: 16px;
    padding: 36px 40px 28px;
    margin-bottom: 24px;
    text-align: center;
    border: 1px solid #4f46e5;
    box-shadow: 0 0 40px rgba(79,70,229,0.3);
}
.hero h1 { font-size: 2.4em; font-weight: 800; color: #fff; margin: 0 0 8px; }
.hero p  { color: #a5b4fc; font-size: 1.05em; margin: 0; }
.badges  { margin-top: 14px; display: flex; justify-content: center; gap: 10px; flex-wrap: wrap; }
.badge   {
    background: rgba(79,70,229,0.3);
    border: 1px solid #6366f1;
    border-radius: 20px;
    padding: 4px 14px;
    font-size: 0.8em;
    color: #c7d2fe;
}

/* Stat cards */
.stat-row { display: flex; gap: 12px; margin-bottom: 20px; }
.stat-card {
    flex: 1;
    background: #1a1d2e;
    border: 1px solid #2d3154;
    border-radius: 12px;
    padding: 16px;
    text-align: center;
}
.stat-val { font-size: 1.8em; font-weight: 800; color: #818cf8; }
.stat-lbl { font-size: 0.75em; color: #6b7280; margin-top: 4px; }

/* Output cards */
.out-card {
    background: #12151f;
    border: 1px solid #2d3154;
    border-radius: 12px;
    padding: 20px;
    margin-top: 8px;
}

/* Solve button */
.stButton > button {
    background: linear-gradient(135deg, #4f46e5, #7c3aed) !important;
    color: white !important;
    font-weight: 700 !important;
    font-size: 1.05em !important;
    border-radius: 10px !important;
    border: none !important;
    padding: 14px 28px !important;
    width: 100% !important;
    box-shadow: 0 4px 20px rgba(79,70,229,0.4);
    transition: opacity 0.2s !important;
}
.stButton > button:hover { opacity: 0.88 !important; }

/* Tab styling */
[data-testid="stTabs"] [role="tab"] {
    font-weight: 600;
    font-size: 0.95em;
    color: #6b7280;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {
    color: #818cf8 !important;
    border-bottom: 2px solid #4f46e5 !important;
}

/* Sidebar example chips */
.example-btn {
    background: #1e2035;
    border: 1px solid #3b3f6b;
    border-radius: 8px;
    padding: 8px 12px;
    margin: 4px 0;
    font-size: 0.85em;
    color: #a5b4fc;
    cursor: pointer;
    width: 100%;
    text-align: left;
}

/* Hide Streamlit branding */
#MainMenu { visibility: hidden; }
footer    { visibility: hidden; }
header    { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

LANGUAGES    = ["Python", "C++", "Java", "JavaScript", "C", "Go", "Rust"]
DIFFICULTIES = ["Beginner", "Intermediate", "Advanced"]

EXAMPLES = [
    "How do I find the nth Fibonacci number?",
    "Implement merge sort and explain each step",
    "Find the longest common subsequence of two strings",
    "How do I reverse a linked list?",
    "Explain binary search with an example",
    "Detect a cycle in a directed graph",
]

# Session state for clicked example
if "example_query" not in st.session_state:
    st.session_state.example_query = ""

# ---------------------------------------------------------------------------
# Main page
# ---------------------------------------------------------------------------

# ── Hero ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <h1>&#x1F9D1;&#x200D;&#x1F4BB; Programming Doubt Solver</h1>
  <p>AI-powered coding assistant for students &mdash; get clear explanations, commented code &amp; learning tips instantly</p>
  <div class="badges">
    <span class="badge">&#x1F916; LLM-Powered</span>
    <span class="badge">&#x1F4DA; Live AI via Groq</span>
    <span class="badge">&#x2728; CodeLlama / StarCoder</span>
    <span class="badge">&#x1F4BB; 7 Languages</span>
  </div>
</div>
""", unsafe_allow_html=True)

# ── Step 1: Quick Examples ───────────────────────────────────────────────────
st.markdown("### Step 1 — Pick an example or type your own question")
st.caption("Click any button below to auto-fill the question box")

cols = st.columns(3)
for i, ex in enumerate(EXAMPLES):
    if cols[i % 3].button(ex, key=ex, use_container_width=True):
        st.session_state.example_query = ex
        st.rerun()

st.markdown("---")

def _default_key() -> str:
    """Pre-fill from the GROQ_API_KEY env var or Streamlit secrets, if present."""
    key = os.environ.get("GROQ_API_KEY", "")
    if not key:
        try:
            key = st.secrets.get("GROQ_API_KEY", "")
        except Exception:
            key = ""
    return key


# ── Step 2: Settings + Question ─────────────────────────────────────────────
st.markdown("### Step 2 — Choose your language & difficulty")

col1, col2 = st.columns(2)
with col1:
    language = st.selectbox("🌐 Programming Language", LANGUAGES, index=0)
with col2:
    difficulty = st.selectbox("🎯 Difficulty Level", DIFFICULTIES, index=0)

with st.expander("🔑  Groq API Key (free — leave blank for demo mode)", expanded=False):
    st.markdown(
        "Get a **free** key at **console.groq.com** → sign up → API Keys → Create key. "
        "No credit card needed. Without a key the app uses built-in demo answers.",
        unsafe_allow_html=False,
    )
    api_key = st.text_input(
        "Paste your Groq API key here",
        type="password",
        value=_default_key(),
        placeholder="gsk_...",
        label_visibility="collapsed",
    )

st.markdown("---")

# ── Step 3: Question box ─────────────────────────────────────────────────────
st.markdown("### Step 3 — Type or edit your question, then click Solve")

query = st.text_area(
    label="Your question",
    label_visibility="collapsed",
    value=st.session_state.example_query,
    placeholder=(
        "e.g. How do I find the nth Fibonacci number?\n"
        "     Implement merge sort in Python\n"
        "     What is dynamic programming?"
    ),
    height=130,
)

if api_key.strip():
    st.caption("✅ Groq API key set — using a live AI model")
else:
    st.caption("ℹ️ No API key — using built-in demo answers. Add a key above for real AI responses.")

solve_clicked = st.button("🔍  Solve My Doubt", use_container_width=True)

# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

if solve_clicked:
    if not query.strip():
        st.warning("Please enter a question first.")
    else:
        with st.spinner("Thinking..." if api_key.strip() else "Loading answer..."):
            explanation, code_block, walkthrough, error_msg, source = solve_doubt(
                query, language, difficulty, api_key
            )

        if source == "none":
            st.error(error_msg)
        else:
            st.success("✅ Answer ready!" if source == "live" else "📚 Demo answer loaded")
            st.markdown("---")

            tab1, tab2, tab3 = st.tabs(["📖  Approach & Explanation", "💻  Code", "🔍  Walkthrough & Tips"])

            with tab1:
                st.markdown(explanation)

            with tab2:
                if code_block:
                    st.markdown(code_block)
                else:
                    st.info("No code section in this answer.")

            with tab3:
                if walkthrough.strip():
                    st.markdown(walkthrough)
                else:
                    st.info("No walkthrough for this answer.")

            st.markdown("---")
            powered_by = f"Groq — {st.session_state.get('model_used', '')}" if source == "live" else "Built-in demo library"
            st.caption(f"Powered by {powered_by}")
