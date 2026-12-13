# Sparse Attention for Long-Context Retrieval

> Sample text for trying the tool. It is synthetic and describes no real paper.

Long-context retrieval models are accurate but scale quadratically in sequence length, which
makes them expensive to train and slow to serve. This paper addresses that cost for
document-level retrieval, where most tokens are irrelevant to the query.

We propose a sparsely gated attention block that selects a fixed number of key spans per query
before the attention softmax. The block is trained jointly with the retriever on 1.2M document
and query pairs, and the gate is regularised so that the selected spans stay stable across
epochs.

Results show that recall@10 improves by 4.1 points on long-document benchmarks while inference
memory falls to 38% of the dense baseline. We also find that the gate transfers to a smaller
reranker with a 1.9 point drop in recall.

A limitation is that we only evaluated on English documents, and the gate's stability was not
tested for inputs longer than 32k tokens. In future work we plan to extend the gating to
multilingual corpora and to measure latency on mobile hardware.
