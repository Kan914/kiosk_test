
#ifndef _PaLog_H_
#define _PaLog_H_

#include <vector>

class PaLog;
extern int PaLog_init();
extern void PaLog_term();
extern PaLog *PaLog_create();
extern void PaLog_destroy(PaLog *ptr);
extern int PaLog_setName(PaLog *ptr,const char *name);
extern int PaLog_setIP(PaLog *ptr,const char *ip);
extern int PaLog_setPort(PaLog *ptr,int port);
extern int PaLog_open(PaLog *ptr);
extern void PaLog_close(PaLog *ptr);
extern int PaLog_send(PaLog *ptr,const char *msg);
extern int PaLog_recv(PaLog *ptr,std::vector<char> &result);
extern int PaLog_sendMessage(PaLog *ptr,const char *msg);

#endif /* _PaLog_H_ */

