
```mermaid
graph TD
%% Node Definitions
Question([User Query])
AnalyzeQuery{Analyze Query<br/><i>Retrieval needed?</i>}

subgraph Retrieval_Engine [Retrieval Engine]
    LLMAgent_Ret["Query Transformation<br/><i>LLM rewrites query</i>"]
    Retriever["Hybrid Retriever<br/>Vector + Keyword"]
    VectorDB[("Vector DB<br/>EU AI Act · NIST RMF · DPDP")]
end

ContextInject["Context Injection<br/>Prompt + chunks + article ref"]

subgraph Governance_Check [AI Governance Pre-check]
    RiskTier["Risk Tier Detection<br/><i>Prohibited · High Risk · Limited · General</i>"]
    JurisdictionCheck["Jurisdiction Check<br/><i>EU · US · India</i>"]
end

LLM_Gen["Generate Answer<br/><i>Grounded in articles only</i>"]

AnalyzeAnswer{Evaluate Answer<br/><i>RAG Triad Check<br/>Faithfulness · Relevance · Groundedness</i>}
subgraph Self_Correction [Self-Correction]
    RetryLimit{Retry Limit<br/>Exceeded?}
    LLMAgent_Rewrite["Rewrite Query<br/><i>LLM refines for better recall</i>"]
    Fallback[["Fallback:<br/>I can't answer this"]]
end
Escalate[["🔺 Escalate<br/>Refer to Compliance"]]
Answer[["✅ Final Answer<br/>Article ref · Risk tier · Grounding score"]]
Question --> AnalyzeQuery
AnalyzeQuery -->|No| LLM_Gen
AnalyzeQuery -->|Yes| LLMAgent_Ret
LLMAgent_Ret --> Retriever
Retriever -->|Search & Filter| VectorDB
VectorDB -->|Top-K Chunks| ContextInject
ContextInject --> RiskTier
RiskTier --> JurisdictionCheck
JurisdictionCheck -->|Risky / Prohibited| Escalate
JurisdictionCheck -->|Safe| LLM_Gen
LLM_Gen --> AnalyzeAnswer
AnalyzeAnswer -->|Pass ≥0.65| Answer
AnalyzeAnswer -->|Fail| RetryLimit
RetryLimit -->|No — retry| LLMAgent_Rewrite
LLMAgent_Rewrite -->|Refined query| AnalyzeQuery
RetryLimit -->|Yes — exhausted| Fallback
Fallback --> Answer
style Question fill:#f5f5f5,stroke:#333
style AnalyzeQuery fill:#fff4dd,stroke:#d4a017
style AnalyzeAnswer fill:#fff4dd,stroke:#d4a017
style RiskTier fill:#f3e8ff,stroke:#9333ea,color:#3b0764
style JurisdictionCheck fill:#f3e8ff,stroke:#9333ea,color:#3b0764
style LLM_Gen fill:#6495ed,stroke:#000,color:#fff
style ContextInject fill:#f8fafc,stroke:#94a3b8
style VectorDB fill:#dae8fc,stroke:#6c8ebf
style Answer fill:#b9e0a5,stroke:#82b366,stroke-width:2px
style Fallback fill:#f8cecc,stroke:#b85450
style Escalate fill:#f3e8ff,stroke:#9333ea,color:#3b0764
style LLMAgent_Ret fill:#e0f7fa,stroke:#00838f
style Retriever fill:#e0f7fa,stroke:#00838f
style LLMAgent_Rewrite fill:#fff4dd,stroke:#d4a017
style RetryLimit fill:#fff4dd,stroke:#d4a017
```
