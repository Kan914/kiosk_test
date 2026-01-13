
#ifndef _PARSESTRING_H_
#define _PARSESTRING_H_

#include <vector>

class ParseString {
public:
	static int parseBool(const char *src,std::vector<char> &array);
	static int parseFloat(const char *src,std::vector<float> &array);
	static int parseDouble(const char *src,std::vector<double> &array);
	static int parseInt(const char *src,std::vector<int> &array);
	static int parseUInt(const char *src,std::vector<unsigned int> &array);
	static int readBool(const char *src,char *array,int size);
	static int readFloat(const char *src,float *array,int size);
	static int readDouble(const char *src,double *array,int size);
	static int readInt(const char *src,int *array,int size);
	static int readUInt(const char *src,unsigned int *array,int size);

	static char *setIntArray(std::vector<char> &buff,const int *value,int num);
	static char *setUIntArray(std::vector<char> &buff,const unsigned int *value,int num);
	static char *setFloatArray(std::vector<char> &buff,const float *value,int num);
	static char *setDoubleArray(std::vector<char> &buff,const double *value,int num);

	static const char *GetIntString(int value,std::vector<char> &buff);
	static const char *GetUIntString(unsigned int value,std::vector<char> &buff);
	static const char *GetFloatString(float value,std::vector<char> &buff);
	static const char *GetDoubleString(double value,std::vector<char> &buff);
};

#endif /* _PARSESTRING_H_ */

