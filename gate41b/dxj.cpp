// SPDX-License-Identifier: LGPL-3.0-or-later
#include "model.hpp"
#include <zstd.h>
#include <openssl/sha.h>
#include <iostream>
#include <fstream>
#include <string>

namespace {
using wire::Bytes;
using wire::read_word;
using wire::put_word;
using dx::require;
constexpr size_t limit=32U<<20;
constexpr uint32_t magic=0x424a5844; // DXJB
constexpr size_t overhead=60;

Bytes sha(const Bytes& bytes) {
    Bytes digest(32);
    require(SHA256(bytes.data(),bytes.size(),digest.data()),"SHA-256 failed");
    return digest;
}

Bytes zpack(const Bytes& b) {
    Bytes out(ZSTD_compressBound(b.size()));
    size_t n=ZSTD_compress(out.data(),out.size(),b.data(),b.size(),19);
    require(!ZSTD_isError(n),"metadata compression");
    out.resize(n);
    return out;
}

Bytes pack(const Bytes& src, bool spatial) {
    require(!src.empty() && src.size()<=limit,"input size");
    jpeg::Frame f;
    Bytes side, payload;
    unsigned mode=spatial ? 2 : 1;
    try {
        f.parse(src);
        // If the input used a rare noncanonical encoding it must not be silently normalized.
        Bytes proof(src.begin(),src.begin()+f.prefix);
        f.render(proof);
        proof.insert(proof.end(),src.begin()+f.end,src.end());
        require(proof==src,"noncanonical stream");
    } catch (const std::invalid_argument& e) {
        mode=0;
        std::cerr<<"bypass: "<<e.what()<<'\n';
    }
    size_t scan=0, metadata=0;
    if (mode) {
        scan=f.end-f.prefix;
        Bytes raw;
        put_word(raw,f.prefix);
        put_word(raw,f.padding.size());
        raw.insert(raw.end(),src.begin(),src.begin()+f.prefix);
        raw.insert(raw.end(),f.padding.begin(),f.padding.end());
        raw.insert(raw.end(),src.begin()+f.end,src.end());
        metadata=raw.size();
        side=zpack(raw);
        trial::Model model;
        model.run(f,spatial);
        payload=model.finish();
    } else payload=src;

    Bytes b;
    for (size_t v : std::array<size_t,6>{magic,mode,src.size(),metadata,side.size(),payload.size()})
        put_word(b,v);
    auto digest=sha(src);
    b.insert(b.end(),digest.begin(),digest.end());
    b.insert(b.end(),side.begin(),side.end());
    b.insert(b.end(),payload.begin(),payload.end());
    put_word(b,wire::crc(b));
    std::cout<<mode<<' '<<scan<<' '<<side.size()<<' '<<payload.size()<<' '<<b.size()<<'\n';
    return b;
}

Bytes unpack(Bytes& b) {
    require(b.size()>=overhead && read_word(b,0)==magic,"bad signature");
    auto check=read_word(b,b.size()-4);
    b.resize(b.size()-4);
    require(wire::crc(b)==check,"packet CRC");
    unsigned mode=read_word(b,4);
    size_t size=read_word(b,8), raw=read_word(b,12), meta=read_word(b,16), coded=read_word(b,20);
    require(mode<=2 && size && size<=limit && meta+coded+56==b.size(),"packet fields");
    Bytes output;
    if (!mode) {
        require(!raw && !meta && coded==size,"bypass size");
        output.assign(b.begin()+56,b.end());
    } else {
        require(raw>=10 && raw<=size+500008 && meta && coded>=4,"segment sizes");
        Bytes side(raw);
        size_t n=ZSTD_decompress(side.data(),raw,b.data()+56,meta);
        require(!ZSTD_isError(n) && n==raw,"metadata stream");
        size_t prefix=read_word(side,0), pads=read_word(side,4);
        require(prefix+pads+10<=raw && pads,"metadata lengths");
        output.assign(side.begin()+8,side.begin()+8+prefix);
        jpeg::Input in{output};
        jpeg::Frame f;
        f.header(in);
        require(f.prefix==prefix && pads==size_t(1+(f.restart?(f.cols*f.rows-1)/f.restart:0)),
                "header or padding length");
        f.padding.assign(side.begin()+8+prefix,side.begin()+8+prefix+pads);
        Bytes data(b.begin()+56+meta,b.end());
        trial::Source source(data);
        trial::Model model(&source);
        model.run(f,mode==2);
        require(source.pos==data.size(),"trailing range data");
        f.render(output);
        output.insert(output.end(),side.begin()+8+prefix+pads,side.end());
    }
    require(output.size()==size,"restored length");
    auto digest=sha(output);
    require(std::equal(digest.begin(),digest.end(),b.begin()+24),"restored SHA-256");
    return output;
}
}  // namespace

int main(int argc,char** argv) try {
    require(argc==4,"usage: dxj pack|flat|unpack INPUT OUTPUT");
    const std::string action=argv[1];
    require(action=="pack" || action=="flat" || action=="unpack","command");
    std::ifstream file(argv[2],std::ios::binary|std::ios::ate);
    std::streamoff length=file.tellg();
    require(length>0 && length<=3*std::streamoff(limit),"file missing or outside size limit");
    file.seekg(0);
    Bytes input(static_cast<size_t>(length));
    require(bool(file.read(reinterpret_cast<char*>(input.data()),length)),"short read");
    auto result=action=="unpack" ? unpack(input) : pack(input,action=="pack");
    // Create only after verification and never overwrite a pre-existing file.
    FILE* dst=std::fopen(argv[3],"wbx");
    require(dst!=nullptr,"cannot create new output");
    auto written=std::fwrite(result.data(),1,result.size(),dst);
    auto status=std::fclose(dst);
    require(written==result.size() && !status,"write failed");
    return 0;
} catch (const std::exception& e) {
    std::cerr<<"dxj: "<<e.what()<<'\n';
    return 1;
}
