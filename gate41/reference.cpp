// SPDX-License-Identifier: LGPL-3.0-or-later
// Independent, one-process-per-file JPEG XL verification and timing.
#include <jxl/decode.h>
#include <jxl/encode.h>
#include <cstdio>
#include <fstream>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

static void check(bool ok) { if (!ok) throw std::runtime_error("libjxl verification failed"); }

int main(int argc,char** argv) try {
    check(argc==4 && JxlEncoderVersion()==11002 && JxlDecoderVersion()==11002);
    std::ifstream f(argv[2],std::ios::binary|std::ios::ate);
    std::streamoff n=f.tellg();
    check(n>0 && n<=32*1024*1024);
    f.seekg(0);
    std::vector<uint8_t> input(n);
    check(bool(f.read(reinterpret_cast<char*>(input.data()),n)));
    size_t cap=2*n+1048576;
    std::unique_ptr<uint8_t[]> data(new uint8_t[cap]);
    size_t size=0;
    if (std::string(argv[1])=="pack") {
        std::unique_ptr<JxlEncoder,decltype(&JxlEncoderDestroy)> enc(JxlEncoderCreate(nullptr),JxlEncoderDestroy);
        check(enc && JxlEncoderStoreJPEGMetadata(enc.get(),JXL_TRUE)==JXL_ENC_SUCCESS);
        auto* fs=JxlEncoderFrameSettingsCreate(enc.get(),nullptr);
        check(fs && JxlEncoderFrameSettingsSetOption(fs,JXL_ENC_FRAME_SETTING_EFFORT,9)==JXL_ENC_SUCCESS);
        check(JxlEncoderAddJPEGFrame(fs,input.data(),input.size())==JXL_ENC_SUCCESS);
        JxlEncoderCloseInput(enc.get());
        uint8_t* ptr=data.get();
        size_t left=cap;
        check(JxlEncoderProcessOutput(enc.get(),&ptr,&left)==JXL_ENC_SUCCESS);
        size=cap-left;
    } else {
        check(std::string(argv[1])=="unpack");
        std::unique_ptr<JxlDecoder,decltype(&JxlDecoderDestroy)> dec(JxlDecoderCreate(nullptr),JxlDecoderDestroy);
        check(dec && JxlDecoderSubscribeEvents(dec.get(),JXL_DEC_JPEG_RECONSTRUCTION|JXL_DEC_FULL_IMAGE)==JXL_DEC_SUCCESS);
        check(JxlDecoderSetInput(dec.get(),input.data(),input.size())==JXL_DEC_SUCCESS);
        JxlDecoderCloseInput(dec.get());
        bool bound=false;
        for (int j=0; j<20; ++j) {
            auto code=JxlDecoderProcessInput(dec.get());
            if (code==JXL_DEC_JPEG_RECONSTRUCTION) {
                check(JxlDecoderSetJPEGBuffer(dec.get(),data.get(),cap)==JXL_DEC_SUCCESS);
                bound=true;
            } else if (code==JXL_DEC_SUCCESS) {
                check(bound);
                size=cap-JxlDecoderReleaseJPEGBuffer(dec.get());
                break;
            } else check(code==JXL_DEC_FULL_IMAGE);
        }
    }
    check(size>0);
    FILE* out=std::fopen(argv[3],"wbx");
    check(out);
    check(std::fwrite(data.get(),1,size,out)==size);
    check(!std::fclose(out));
    return 0;
} catch (const std::exception& e) {
    std::fprintf(stderr,"%s\n",e.what());
    return 1;
}
