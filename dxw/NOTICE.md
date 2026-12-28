# Attribution and distribution scope

DXW is a research project by Nguyễn Cảnh Lâm (nclamvn). The project and publication materials were developed with AI assistance. This release presents internal experiments and is open for independent review.

The existing DX-Audio licensing notices remain in place. This publication does not relicense the historical sources, third-party materials, model checkpoints or data. Retain the notices and applicable terms in each package. Where no reuse license is stated for a component, contact the project maintainer before redistributing it.

* [llama.cpp](https://github.com/ggml-org/llama.cpp) and GGML are used for CPU inference. See [the bundled notice](LICENSE-llama.cpp). The builder obtains the pinned upstream source separately.
* The early snapshot includes the original DX-Audio notices, LGPL and GPL texts and the packMP3 credits in the upstream folders. Historical visualization sources retain their accompanying notices.
* Model weights, input media, credentials and native executables are excluded. The primary checkpoint is [Qwen/Qwen2.5-3B-Instruct](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct) at the revision in [source.json](benchmark/source.json). Use the publisher's license for that checkpoint. See the original model cards for the optional comparisons.
* The CPU decoder assumes trusted input files. Checksums help detect corruption. They do not establish the identity of the publisher or make arbitrary inputs safe.

For citation, include the exact Git commit and state that eight of thirty planned long pairs were completed.
