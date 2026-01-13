
#ifndef _STR2_H_
#define _STR2_H_

#ifdef _MSC_VER
#include <windows.h>
#endif/*_MSC_VER*/
#include <wchar.h>
#include <vector>

extern void str2_clr(std::vector<char> &dst);
extern void str2_addDelm(std::vector<char> &p);
extern void str2_cpy(std::vector<char> &dst,const char *src);
extern void str2_cat(std::vector<char> &dst,const char *src);
extern void str2_cat(std::vector<char> &dst,int src);

extern wchar_t *utf8_to_wchar(std::vector<wchar_t> &dst,const char *src);
extern char *wchar_to_utf8(std::vector<char> &dst,const wchar_t *src);
extern const char *str2_sprintf(std::vector<char> &dst,const char *fmt, ...);

#endif /* _STR2_H_ */

