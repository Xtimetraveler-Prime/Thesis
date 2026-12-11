/* Actual C runtime via ctypes, only test allocation glue. */
#include <stdlib.h>
#include "m08_application_native.h"
struct na_session *new_session(void){return calloc(1,sizeof(struct na_session));}
void delete_session(struct na_session *s){free(s);}
int init_session(struct na_session *s,const struct na_io *io,void *ctx,
                 const struct na_model *m,na_u32 polls){return na_init(s,io,ctx,m,polls);}
int run_session(struct na_session *s,const na_u8 *p,unsigned n,struct na_result *r,
                struct na_row *rows,unsigned count){return na_run(s,p,n,r,rows,count);}
int failed_session(struct na_session *s){return s->failed;}
