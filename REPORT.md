# Báo cáo Lab Day 17 — Agent Knowledge Base

**Họ tên:** Trần Xuân Trường · **MSSV:** 2A202603617 · **Ngày:** 01/12/2026  
**Provider/model:** Vilao, OpenAI-compatible; chib/deepseek-v4.1-flash cho cả hai tier. BM25, không embedding.

## 0. Đọc repo

Các hệ thống retrieval dùng chung generator, prompt trả lời và model; khác nhau ở context. llm.chat cache kết quả và latency gốc; llm.imap cộng usage worker vào thread gọi. Benchmark tách usage judge khỏi hệ thống trả lời. Closed-book dùng prompt không retrieval làm mốc so sánh.

Metadata gồm url, title, section, prev, next, links, symbols; loader thêm slug và markdown. Graph dùng next cho NEXT, links cho LINKS_TO, symbols cho MENTIONS/MEMBER_OF; agent khám phá links/next. Prev được giữ nhưng chưa tạo cạnh riêng. Giả thuyết ban đầu: multi_hop, cross_component, conflict và aggregation có thể cần nhiều nguồn hơn flat top-k.

## 1. Khám phá corpus

| Section | Trang | Section | Trang |
|---|---:|---|---:|
| about | 5 | basics | 8 |
| best-practices | 7 | examples | 13 |
| features | 12 | graph-nexus | 3 |
| installing | 10 | integrations | 6 |
| site | 1 | timeline-js | 24 |
| timeline-react | 21 | **Tổng** | **110** |

Dài nhất: graph-nexus-timeline-js-api, **41.246 ký tự body**; ngắn nhất: examples-teammessages, **105**. Jaccard shingle 5 từ ≥ 0,5, chỉ so khác section, cho **16 cặp gần trùng** và **16 trang duplicate → canonical**. Top symbol theo số trang: Chart.load 12, Chart.layout 10, Chart.foreground 8. Trang API dài và tài liệu gần trùng giữa framework có thể chiếm top-k; thông tin phiên bản/ràng buộc lại nằm rải ở nhiều trang.

## 2. Chunking, BM25 và flat RAG

Đo top-6 chunk rồi recall theo gold page; mẫu số là số gold page.

| Câu | Số gold page | Fixed | Heading |
|---|---:|---:|---:|
| q01 | 1 | 1/1 | 1/1 |
| q06 | 2 | 2/2 | 2/2 |
| q09 | 2 | 1/2 | 1/2 |
| q11 | 3 | 2/3 | 3/3 |
| q18 | 2 | 1/2 | 1/2 |

Gold tương ứng: q01 WebGL; q06 Self Links + Graph Centrality; q09 Map Mode + Combos; q11 PDF Export + Security + Third-party Libraries; q18 Deprecation Process + Upgrading.

Trung bình 23 câu có gold: fixed **92,03%**, heading **93,48%**; loại q24/q25 khỏi trung bình. Breadcrumb giữ tiêu đề và đường dẫn heading để chunk có ngữ cảnh. Tokenizer giữ tên API đầy đủ, đồng thời tách dotted name/camelCase. Heading cải thiện q11 nhưng chưa giải quyết thiếu nguồn ở q09/q18. Cùng top-k không có nghĩa cùng số ký tự context.

## 3. Agentic loop

| Câu | Bước | Trace thực tế | Dừng vì |
|---|---:|---|---|
| q01 | 1 | answer | sufficient=True |
| q25 | 4 | search → search → follow_links → answer | sufficient=True; vẫn từ chối vì không có hướng dẫn Svelte |
| q24 | 4 | search → search → follow_links → search | hết max_steps; sufficient=False; từ chối giá license |

q25 follow links từ graph-nexus-installing-installing-graph-nexus; q24 từ graph-nexus-integrations-third-party-libraries. Trace đầy đủ nằm trong kết quả benchmark. Loop có fallback khi judge parse lỗi và dừng nếu tool không thêm evidence mới.

Trên 25 câu: flat dùng **25 calls, 26.201/5.058 token vào/ra**; agentic **62 calls, 64.582/11.560 token**. Agentic thêm 37 calls, 38.381 input và 6.502 output token; latency 6,59s so với 2,95s. q07 tăng từ 0,5 lên 1, nhưng q11 dừng ngay khi chưa có phía “writer built in”: sufficiency judge vẫn có thể đánh giá nhầm.

## 4. Compiled wiki và mâu thuẫn

Đã có facts cho **110/110 trang**, **22 bài chủ đề**, 16 duplicate và 31 dòng conflict. Một JSON notes sai cấu trúc đã được retry. Trích phần đầu dòng trong dependencies-security.md:

> CONFLICT: PDF export requires no extra dependency, import or script tag because the PDF writer is built in [graph-nexus-features-pdf-export] vs PDF export uses PDFKit and can also use SVG-to-PDFKit [graph-nexus-integrations-third-party-libraries]

Đối chiếu: [PDF Export](data/raw/graph-nexus-features-pdf-export.md) dòng 20 nói không cần cài/import thêm; [Third-party Libraries](data/raw/graph-nexus-integrations-third-party-libraries.md) dòng 25 và [Security](data/raw/graph-nexus-about-security.md) dòng 27 nói cần PDFKit. Wiki q11 nêu cả hai phía, đạt 1; flat/agentic/graph/hybrid chỉ 0,5. Không coi cả 31 dòng là mâu thuẫn đã xác minh: khác biệt core/optional hoặc phiên bản cũng có thể bị gắn nhãn conflict.

## 5. Knowledge graph

Graph đầy đủ: **1.272 node / 4.491 cạnh**; bản không LLM trước đó: 398/1.398.

| Nhóm | Thống kê theo loại | Tổng |
|---|---|---:|
| Node deterministic | Page 110; Section 11; Symbol 266; Object 11 | 398 |
| Node semantic mới | Feature 285; Method 75; Option 163; Event 44; Library 49; Mode 33; Component 99; Value 126 | 874 |
| Cạnh deterministic | IN_SECTION 110; NEXT 95; LINKS_TO 347; MENTIONS 434; MEMBER_OF 256 | 1.242 |
| Cạnh LLM | REQUIRES 242; CONFIGURED_BY 266; DEFAULT_IS 99; ALTERNATIVE_TO 56; REPLACED_BY 23; INCOMPATIBLE_WITH 41; IGNORES 59; PART_OF 221 | 1.007 |
| Cạnh derived | MENTIONED_IN 1.472; RELATED 770 | 2.242 |

110/110 phản hồi trích xuất parse được mảng JSON. Trong **1.009 candidate**, loại sai ontology **0%**, sai evidence **2/1.009 ≈ 0,20%**; giữ 1.007. Tỷ lệ qua bộ lọc không phải độ chính xác ngữ nghĩa.

Ba triple hữu ích: **map mode REQUIRES Leaflet.js** (basics-map-mode); **map mode INCOMPATIBLE_WITH view3d** (features-3d-view); **bind REPLACED_BY chart.on** (basics-events-basics). Mỗi triple có source và evidence.

Ví dụ sai lệch lọt bộ lọc: **map mode REQUIRES Leaflet 1.3.4**. Câu gốc chỉ nói phiên bản *cũ hơn* 1.3.4 gây lỗi; node này làm mất điều kiện **≥ 1.3.4**. Evidence có thật, ontology hợp lệ, nhưng kiểm tra từ trùng không xác minh phép so sánh phiên bản.

## 6. GraphRAG và q11

q11 có nguồn PDF Export, Security, Third-party Libraries trong subgraph; graph và flat heading đều recall 100%, nhưng cùng chỉ 0,5 điểm: đáp án chọn phía PDFKit hoặc giải thích thành core/optional, không chỉ ra mâu thuẫn.

Cùng seed, 2 hop: cutoff cho **236 node / 521 cạnh / 9.084 ký tự context**; bỏ cutoff cho **490 / 1.423 / 9.490**. Graph tăng mạnh nhưng context tăng ít vì giới hạn 40 facts và 6 passages. Recall cả hai là 100%. Generator của bản bỏ cutoff vẫn chọn phía PDFKit và không nêu mâu thuẫn; đối chiếu nguồn cho 0,5, tương tự bản mặc định. Đây là điểm đối chiếu nguồn, không phải một lượt LLM-judge mới. Page recall tính cả nguồn trong facts/citation, không có nghĩa toàn bộ nội dung trang đã vào prompt.

## 7. Benchmark và đối chiếu

Đủ **150 kết quả mới nhất**, không còn system error. Accuracy là trung bình điểm judge 0/0,5/1; recall bỏ câu không có gold. Calls/token/latency không gồm judge.

| System | Accuracy | Recall | Latency (s) | Calls/q | Token vào/ra mỗi q | USD/q* | Errors |
|---|---:|---:|---:|---:|---:|---:|---:|
| closed_book | 42% | 0% | 15,31 | 1,0 | 70 / 977 | 0,00006155 | 0 |
| flat | 94% | 93% | 2,95 | 1,0 | 1.048 / 202 | 0,00002874 | 0 |
| agentic | 96% | 92% | 6,59 | 2,5 | 2.583 / 462 | 0,00006860 | 0 |
| wiki | 90% | 96% | 3,32 | 1,0 | 2.337 / 225 | 0,00005010 | 0 |
| graph | 82% | 100% | 2,93 | 1,0 | 2.788 / 209 | 0,00005610 | 0 |
| hybrid | 82% | 100% | 3,20 | 1,0 | 2.828 / 219 | 0,00005730 | 0 |

| Loại câu | Kết quả nổi bật |
|---|---|
| single_hop, n=13 | flat/agentic 100%; graph/hybrid 81% |
| multi_hop, n=4 | flat/agentic/wiki 87,5%; graph/hybrid 75% |
| cross_component, n=3 | flat/agentic 100%; wiki 66,7%; graph/hybrid 83,3% |
| aggregation, n=2 | agentic/wiki/graph/hybrid 100%; flat 75% (q07 chỉ 0,5) |
| conflict, n=1 | wiki 100%; các hệ retrieval khác 50% (q11) |
| unanswerable, n=2 | cả sáu hệ 100% |

Recall không giải thích hết accuracy: q11 graph recall 100% nhưng 0,5 điểm; q09 flat recall 50% vẫn 1 điểm vì Map Mode đã chứa đủ ba ý về combo. Gold-page coverage không đo trực tiếp việc đủ ý hoặc phát hiện mâu thuẫn.

**Chi phí index và hòa vốn**

| Index | Calls | Input/output token | Thời gian LLM (s) | Ước tính VNĐ |
|---|---:|---:|---:|---:|
| wiki | 133 | 219.884 / 320.062 | 2.726,5 | 607,55346 |
| graph | 110 | 143.312 / 406.092 | 3.148,6 | 715,91040 |

Giá [Vilao/Chipu](https://vilao.ai/model/chib/deepseek-v4.1-flash) ngày 01/12/2026: **405 input / 1.620 output / 162 cache-read VNĐ mỗi triệu token**. Cột USD ước tính hậu kỳ dùng **26.170 VNĐ/USD** ([Vietcombank](https://portal.vietcombank.com.vn/Usercontrols/TVPortal.TyGia/pXML.aspx)). Chưa lưu token cache-hit nên tính input thường; không gồm judge/retry/probe. **Tổng thực trả tôi xác nhận: 0,30 USD**, ghi riêng với ước tính. Giá 0 lúc chạy được giữ ở `*_at_run`; điểm/token không đổi. [Chi tiết](docs/PRICING.md).

Với D = cost_flat − cost_system > 0, N = ceil(cost_index/D). Wiki thêm **1.289,28 input + 22,72 output token/câu**; graph thêm **1.740,40 + 6,88**. Theo giá trên, D của wiki **−0,558964 VNĐ/câu**, graph **−0,716008**; index có chi phí dương nên **không có hòa vốn hữu hạn theo mô hình token không cache của lab**. Cache phía nhà cung cấp có thể đổi kết luận nếu đo riêng.

**Đối chiếu 5 đáp án với nguồn**

Tôi đã kiểm tra lại và duyệt năm đáp án dưới đây ngày 01/12/2026, đối chiếu với tài liệu nguồn và điểm judge.

| Câu / hệ | Judge | Đối chiếu | Bằng chứng |
|---|---:|---:|---|
| q01 / flat | 1 | 1 | WebGL:31 xác nhận GraphNexus.webGLSupport() |
| q09 / flat | 1 | 1 | Map Mode:147,160 đủ đóng/mở lại/không mở combo |
| q11 / graph | 0,5 | 0,5 | PDF Export:20 khác Security:27; đáp án không nêu mâu thuẫn |
| q18 / agentic | 0,5 | 0,5 | Deprecation:27 đúng major + 6 tháng; thiếu nhịp hằng năm ở Upgrading:18 |
| q24 / flat | 1 | 1 | Từ chối đúng; corpus không cung cấp giá license/developer seat |

Kết quả kiểm tra tay đồng ý **5/5** với judge; năm trường hợp này chưa chứng minh judge luôn đúng. Judge cùng model generator có thể ưu tiên cách diễn đạt quen thuộc, độ dài hoặc tự hợp lý hóa đáp án.

**Độ bất định và giới hạn**

Paired bootstrap 1.000 lần trên 25 question id, seed 17: chênh accuracy so với flat là agentic **+2 điểm % [0; +6]**; wiki **−4 [−16; +6]**; graph/hybrid **−12 [−24; 0]**. Các khoảng chứa/chạm 0, chưa đủ bằng chứng kết luận ưu thế chắc chắn. Agentic chỉ hơn flat ở q07.

Mẫu chỉ 25 câu, gồm 1 conflict và 2 aggregation; kết quả sau phục hồi lỗi API bằng tăng output khi phản hồi rỗng. Latency không cộng mọi lần thất bại; cache phát lại latency gốc. Bonus graph thắng ≥15 điểm % chưa đạt: nhóm multi_hop + cross_component + conflict có flat 87,5%, graph/hybrid 75%.

**Bonus global summaries:** Louvain tạo **8 cộng đồng phủ 110 trang**. `global_rag.py` dùng LLM viết báo cáo cộng đồng; map cả 8 báo cáo thành điểm có nguồn/relevance, lọc/rank rồi reduce bằng generator chung. Evidence phải khớp fact trong notes. Đo bằng judge chung: **q07=0,5; q21=1; trung bình 75%**, recall 100%, không lỗi; flat 75%, graph 100%. q07 thiếu PageRank và sai khi nói chỉ betweenness xét hướng; chưa cải thiện accuracy. Chạy thật dùng **28/32 request bổ sung**: 8 index + 20 map/reduce/judge; giữ nguyên 150 kết quả gốc. Đã triển khai và đo tiêu chí global summaries. [Phương pháp](docs/GLOBAL_MAP_REDUCE.md), [kết quả/đáp án](docs/GLOBAL_BONUS_RESULTS.md). Mẫu n=2 và notes LLM hạn chế kết luận.

## 8. Khuyến nghị

Tôi chọn heading BM25 + flat RAG làm baseline cho corpus này: 94% điểm, một logical call/câu, không cần index LLM. Agentic phù hợp khi cần khám phá thêm nguồn, nhưng mức tăng 2 điểm % chưa chắc chắn và tốn nhiều token/calls hơn. Wiki hữu ích rõ ở mâu thuẫn PDF; graph cần cải thiện xếp hạng passages và giữ ràng buộc ngữ nghĩa trước khi đầu tư thêm vào index.

Nguồn: [benchmark](out/benchmark.md), [index costs](out/index_costs.json); lệnh tái lập và kiểm thử trong [README](README.md).
