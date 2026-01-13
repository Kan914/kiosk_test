
#include "str2.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <stdarg.h>
#include <locale.h>

void str2_clr(std::vector<char> &dst)
{
	dst.resize(1);
	dst[0] = '\0';
}
void str2_cpy(std::vector<char> &dst,const char *src)
{
	if( src ){
		int size = (int)strlen(src) + 1;
		dst.resize( size );
		memcpy(&dst[0], src, size);
	}
	else{
		dst.resize(0);
	}
}
void str2_cat(std::vector<char> &dst,const char *src)
{
	int add_size = (int)strlen(src)+1;
	int dst_len = 0;
	if( dst.size() )
		dst_len = (int)strlen(&dst[0]);
	dst.resize( dst_len+add_size );
	memcpy(&dst[dst_len], src, add_size);
}
void str2_cat(std::vector<char> &dst,int src)
{
	int dst_len = 0;
	if( dst.size() )
		dst_len = (int)strlen(&dst[0]);
	dst.resize( dst_len+2 );
	dst[dst_len] = src;
	dst[dst_len+1] = '\0';
}
void str2_addDelm(std::vector<char> &p)
{
#ifdef _MSC_VER
	const int delm = '\\';
#else
	const int delm = '/';
#endif/*_MSC_VER*/
	int len = (int)strlen( &p[0] );
	if( p[len-1] != delm ){
		p.resize( len+2 );
		p[len] = delm;
		p[len+1] = '\0';
	}
}

#ifdef _MSC_VER
wchar_t *utf8_to_wchar(std::vector<wchar_t> &dst,const char *src)
{
	if( src ){
		int size = (int)strlen(src) + 1;
		dst.resize( size );
		//  UTF8→Unicode
		MultiByteToWideChar(
			CP_UTF8,
			0,
			src,
			-1,
			&dst[0],
			size);
	}
	else{
		dst.resize(1);
		dst[0] = L'\0';
	}
	return &dst[0];
}
char *wchar_to_utf8(std::vector<char> &dst,const wchar_t *src)
{
	if( src ){
		int len = (int)wcslen(src);
		int size = (len * 4) + 1;
		dst.resize( size );
		// Unicode → UTF8
		WideCharToMultiByte(
			CP_UTF8,
			0,
			src,
			-1,
			&dst[0],
			size,
			0,
			0);
	}
	else{
		dst.resize(1);
		dst[0] = '\0';
	}
	return &dst[0];
}
#else
wchar_t *utf8_to_wchar(std::vector<wchar_t> &dst,const char *src)
{
	if( src ){
		//setlocale(LC_ALL, "ja_JP.utf8");
		setlocale(LC_ALL, "");
		int mbslen = (int)mbstowcs(NULL, src, 0);
		if( mbslen < 0 )
			goto L_err;
		dst.resize( mbslen+1 );

		mbslen = (int)mbstowcs(&dst[0], src, mbslen+1);
		if( mbslen < 0 )
			goto L_err;
	}
	else{
L_err:
		dst.resize(1);
		dst[0] = L'\0';
	}
	return &dst[0];
}
char *wchar_to_utf8(std::vector<char> &dst,const wchar_t *src)
{
	if( src ){
		int mbslen = (int)wcstombs(NULL, src, 0);
		if( mbslen < 0 )
			goto L_err;
		dst.resize( mbslen+1 );

		mbslen = (int)wcstombs(&dst[0], src, mbslen+1);
		if( mbslen < 0 )
			goto L_err;
	}
	else{
L_err:
		dst.resize(1);
		dst[0] = '\0';
	}
	return &dst[0];
}
#endif/*_MSC_VER*/

/* va_copy is a C99 feature. In C89 implementations, it's sometimes
   available as __va_copy. If not, memcpy() should do the trick. */
#ifndef va_copy
#ifdef __va_copy
#define va_copy __va_copy
#else
#define va_copy(a, b)  memcpy(&(a), &(b), sizeof(va_list))
#endif
#endif

const char *str2_sprintf(std::vector<char> &dst,const char *fmt, ...)
{
	va_list args;
	va_start(args, fmt);

	va_list args_cp;
	va_copy(args_cp, args);
	int len = vsnprintf(NULL, 0, fmt, args_cp);
	va_end(args_cp);

	if( len < 0 )
		len = 4095;

	dst.resize( len + 1 );
	vsnprintf(&dst[0], dst.size(), fmt, args);
	va_end(args);

	return &dst[0];
}
