from pathlib import Path
import sys
s=Path('../added/run.cpp').read_text()
s=s[s.index('#define main'):]
s=s.replace('int cap=stoi','nt=omp_get_max_threads();check(nt>=1&&nt<=9);int cap=stoi').replace('cap<=4096','cap<=8192')
s=s.replace('num_threads(6)','num_threads(nt)').replace('omp_get_num_threads()==6&&sched_getcpu()==2+omp_get_thread_num()','omp_get_num_threads()==nt')
s=s.replace('cp.n_threads_batch=6','cp.n_threads_batch=nt').replace('begin_dx(6','begin_dx(nt')
s=s.replace('check(e.rows>=1&&e.rows<=151936&&e.bytes<=2ull*e.rows*e.cols&&e.n<=e.bytes+16384);','check(e.rows>=1&&e.rows<=151936&&e.bytes<=2ull*e.rows*e.cols&&e.n<=e.bytes+16384);')
a=s.index(' auto start=omp');b=s.index(' begin_dx(nt',a);c=s.index(' pick_dx();',b)
new="""
#ifdef MATCHED
 begin_dx(nt,2048,11008);dx_mode=2;return;
#elif defined(DIRECT)
 begin_dx(nt,2048,11008);
 int fd=open(archive,O_RDONLY);check(fd>=0);struct stat st;check(!fstat(fd,&st));
 auto base=(const B*)mmap(nullptr,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);check(base!=MAP_FAILED);
 close(fd);madvise((void*)base,st.st_size,MADV_WILLNEED);
 check(st.st_size>=16&&!memcmp(base+st.st_size-16,"DX63END000000000",16));
 #pragma omp parallel for num_threads(nt) schedule(dynamic,1)
 for(size_t j=0;j<blocks.size();j++){
  auto &b=blocks[j];
  check(b.at<=size_t(st.st_size)-16 && b.n<=size_t(st.st_size)-16-b.at && b.at%64==0);
  check(digest59(base+b.at,b.n)==b.digest);
 }
 for(auto&b:blocks)attach_dx(b.gg,b.rows,b.cols,true,base+b.at,b.n);
#else
"""
s=s[:a]+new+s[a:c]+'#endif\n'+s[c:]
s=s.replace('if(stock){','#ifdef MATCHED\n if(true){\n#else\n if(stock){\n#endif\n')
s=s.replace('dx_mode=1;','\n#ifdef MATCHED\n dx_mode=2;\n#else\n dx_mode=1;\n#endif\n')
s=s.replace('\\n','\\n')
Path(sys.argv[1],'build/main63.cpp').write_text(s)
