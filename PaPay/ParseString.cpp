
#define _CRT_SECURE_NO_WARNINGS

#include "ParseString.h"
#include "str2.h"
#include <stdio.h>
#include <string.h>


static int getBoolValue(const char *str,char &value)
{
	int ivalue;
	if( sscanf(str, "%d", &ivalue) != 1 )
		return 0;
	value = ivalue? 1: 0;
	return 1;
}
static int getFloatValue(const char *str,float &value)
{
	if( sscanf(str, "%f", &value) != 1 )
		return 0;
	return 1;
}
static int getDoubleValue(const char *str,double &value)
{
	if( sscanf(str, "%lf", &value) != 1 )
		return 0;
	return 1;
}
static int getIntValue(const char *str,int &value)
{
	if( sscanf(str, "%d", &value) != 1 )
		return 0;
	return 1;
}
static int getUIntValue(const char *str,unsigned int &value)
{
	if( sscanf(str, "%u", &value) != 1 )
		return 0;
	return 1;
}

#define Def_parseArray(name,data_type)\
int ParseString::parse##name(const char *src,std::vector<data_type> &array)\
{\
	array.resize(0);\
	if( !src ) return 0;\
	std::vector<char> buff;\
	data_type val;\
	const char *p0 = src;\
	while(1){\
		int c = *p0++;\
		switch( c ){\
		case '\0':\
		case ' ':\
		case '\t':\
		case '\r':\
		case '\n':\
			if( buff.size() ){\
				buff.push_back('\0');\
				if( !get##name##Value(&buff[0], val) )\
					goto L_exit;\
				array.push_back( val );\
				buff.resize(0);\
			}\
			if( c == '\0' )\
				goto L_exit;\
			break;\
		default:\
			buff.push_back(c);\
		}\
	}\
L_exit:\
	return (int)array.size();\
}
Def_parseArray(Bool,char)
Def_parseArray(Float,float)
Def_parseArray(Double,double)
Def_parseArray(Int,int)
Def_parseArray(UInt,unsigned int)
#undef Def_parseArray

#define Def_readArray(name,data_type)\
int ParseString::read##name(const char *src,data_type *array,int size)\
{\
	std::vector<data_type> fdata;\
	parse##name( src, fdata );\
	if( fdata.size() != size )\
		return 0;\
	memcpy(array, &fdata[0], size * sizeof(data_type));\
	return 1;\
}
Def_readArray(Bool,char)
Def_readArray(Float,float)
Def_readArray(Double,double)
Def_readArray(Int,int)
Def_readArray(UInt,unsigned int)

#undef Def_readArray

/////////////////////////////////////////////////////////////////////////////
const char *ParseString::GetIntString(int value,std::vector<char> &buff)
{
	buff.resize(32);
	//sprintf(&buff[0], "%d", value);
	sprintf(&buff[0], "%d", value);
	return &buff[0];
}
const char *ParseString::GetUIntString(unsigned int value,std::vector<char> &buff)
{
	buff.resize(32);
	//sprintf(&buff[0], "%u", value);
	sprintf(&buff[0], "%u", value);
	return &buff[0];
}
const char *ParseString::GetFloatString(float value,std::vector<char> &buff)
{
	buff.resize(32);

	char *p = &buff[0];
	//sprintf(p, "%#f", value);
	sprintf(p, "%#f", value);
	p += (strlen(p)-1);
	while( *p == '0' )
		*p-- = 0;
	if( *p == '.' )
		*p = 0;

	return &buff[0];
}
const char *ParseString::GetDoubleString(double value,std::vector<char> &buff)
{
	buff.resize(40);
	//sprintf(&buff[0], "%.15e", value);
	sprintf(&buff[0], "%.15e", value);
	return &buff[0];
}

#define Def_setArray(type_,dtype_)\
char *ParseString::set##type_##Array(std::vector<char> &buff,const dtype_ *value,int num)\
{\
	std::vector<char> tmp;\
	buff.clear();\
	int i = 0;\
	while(1){\
		str2_cat(buff, Get##type_##String(value[i], tmp));\
		if( ++i >= num )\
			break;\
		str2_cat(buff, " ");\
	}\
	return &buff[0];\
}
Def_setArray(Int,int)
Def_setArray(UInt,unsigned int)
Def_setArray(Float,float)
Def_setArray(Double,double)

