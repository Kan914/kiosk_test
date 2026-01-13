
// Python関連の構造体を利用するため、Python.h をインポート
#include <Python.h>
#include <string.h>

//extern int PaLog_init();
//extern void PaLog_term();
extern int PaPay_start();
extern int PaPay_end();
extern int PaPay_getInt(const char *name);
extern int PaPay_setInt(const char *name,int value);
extern const char *PaPay_getString(const char *name);
extern int PaPay_setString(const char *name,const char *value);
extern int PaPay_exec(const char *name);

// 初期化関数
static PyObject *start_(PyObject *self, PyObject *args) {
	int32_t result_val = PaPay_start();
	return PyLong_FromLong(result_val);
}

// 狩猟関数
static PyObject *end_(PyObject *self, PyObject *args) {
	int32_t result_val = PaPay_end();
	return PyLong_FromLong(result_val);
}

// 文字列を受け取り 該当する値を設定
static PyObject* getInt_(PyObject *self, PyObject *args){
	// 数値を受け取るための変数を作成する
	const char *p_argstr;
	// 受け取った args を展開
	if( !PyArg_ParseTuple(args, "s", &p_argstr) )
	{
		// 引数の取得に失敗した場合はエラー終了
		return NULL;
	}
	int32_t result_val = PaPay_getInt( p_argstr );
	return PyLong_FromLong(result_val);
}

// 文字列と数値を受け取り 該当する整数値を返す
static PyObject* setInt_(PyObject *self, PyObject *args){
	// 数値を受け取るための変数を作成する
	const char *p_argstr;
	int p_argvalue;
	// 受け取った args を展開
	if( !PyArg_ParseTuple(args, "si", &p_argstr, &p_argvalue) )
	{
		// 引数の取得に失敗した場合はエラー終了
		return NULL;
	}
	int32_t result_val = PaPay_setInt(p_argstr, p_argvalue);
	return PyLong_FromLong(result_val);
}

// 文字列を受け取り 該当する文字列を返す
static PyObject* getString_(PyObject *self, PyObject *args){
	// 数値を受け取るための変数を作成する
	const char *p_argstr;
	// 受け取った args を展開
	if( !PyArg_ParseTuple(args, "s", &p_argstr) )
	{
		// 引数の取得に失敗した場合はエラー終了
		return NULL;
	}
	const char *result_val = PaPay_getString( p_argstr );
	//const char *result_val = "";
	return PyUnicode_FromString( result_val );
}

// 文字列を受け取り 該当する文字列を設定
static PyObject* setString_(PyObject *self, PyObject *args){
	// 数値を受け取るための変数を作成する
	const char *p_argstr;
	const char *p_argvalue;
	// 受け取った args を展開
	if( !PyArg_ParseTuple(args, "ss", &p_argstr, &p_argvalue) )
	{
		// 引数の取得に失敗した場合はエラー終了
		return NULL;
	}
	int32_t result_val = PaPay_setString(p_argstr, p_argvalue);
	return PyLong_FromLong(result_val);
}

// 文字列の引数を受け取り 実行する
static PyObject* exec_(PyObject *self, PyObject *args){
	// 数値を受け取るための変数を作成する
	const char *p_argstr;
	// 受け取った args を展開
	if( !PyArg_ParseTuple(args, "s", &p_argstr) )
	{
		// 引数の取得に失敗した場合はエラー終了
		return NULL;
	}
	int32_t result_val = PaPay_exec( p_argstr );
	return PyLong_FromLong(result_val);
}

// 外部から参照できるメソッドの定義
static PyMethodDef PaPayMethods[] = {
	// 以下のフォーマットで Python から呼び出すことのできるメソッドを定義する
	// {(参照時の関数名), (C言語内の関数名), (引数の定義), (関数の説明文)}
	// 引数を受け取らない場合は引数の定義に METH_NOARGS を設定する
	{"start", (PyCFunction)start_, METH_NOARGS, "start"},
	{"end", (PyCFunction)end_, METH_NOARGS, "end"},
	{"getInt", (PyCFunction)getInt_, METH_VARARGS, "getInt(name)"},
	{"setInt", (PyCFunction)setInt_, METH_VARARGS, "setInt(name,value)"},
	{"getString", (PyCFunction)getString_, METH_VARARGS, "getString(name)"},
	{"setString", (PyCFunction)setString_, METH_VARARGS, "setString(name,value)"},
	{"exec", (PyCFunction)exec_, METH_VARARGS, "exec(name)"},
	// 終端を示す
	{NULL, NULL, 0, NULL}
};

//モジュールの定義
static struct PyModuleDef PaPayModule = {
	PyModuleDef_HEAD_INIT,  // 固定値(常に PyModuleDef_HEAD_INIT で初期化する)
	"PaPay",			 // モジュールの名前
	"PaPay description", // モジュールの説明文
	-1,					 // メモリ確保の指定(-1は静的な領域を確保しない)
	PaPayMethods		 // メソッドの定義への参照
};

// モジュールの初期化関数
PyMODINIT_FUNC PyInit_PaPay (void) {
	//PaLog_init();

	// 構造体の初期化やモジュールの作成を行う
	// モジュールの作成
	return PyModule_Create(&PaPayModule);
}
