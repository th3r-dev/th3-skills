# social-media

Social and blog content, a sub-skill of [marketing](../SKILL.md) with its own sub-skills.

| Sub-skill | What it does |
|---|---|
| [`blog-post`](blog-post/SKILL.md) | Five titles, six typed hooks and a Thai or English post, grounded only in supplied facts, closed with an "if you want ..." hook and a hire link; every draft written and checked with `tubsub`, checked with `bench_post.py` |
| [`blog-cover`](blog-cover/SKILL.md) | The post's cover at 1200 × 630 and 1920 × 1080, rendered by design's banner-design engine (`cover` layout) and benched; Thai in Kanit, Anuphan and Mali |

Benchmark cases are TOON files in [`benchmarks/`](benchmarks/): the prompt, its English translation,
the facts a post may cite and a rubric. The worked case is
[banner-making-of](examples/banner-making-of/RESULTS.md).

The agent's instructions are in [SKILL.md](SKILL.md).

```
npx skills@latest add th3r-dev/th3-skills --skill marketing
```

[tubsub](https://github.com/th3r-dev/tubsub) is a separate skill; install it for the Thai and English review passes. `kien-thai` adds depth for long Thai posts.
