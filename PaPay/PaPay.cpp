/*
*/
#include <stdio.h>
#include <string.h>
#include "ftd2xx.h"

#define Enable_PaLog 1
#define Enable_DebugLog 1
#define Enable_NewTubeCount 1

#if Enable_PaLog
#include "PaLog.h"
#include <stdarg.h>
#include <vector>
#endif /*Enable_PaLog*/

#include <pthread.h>

#include <unistd.h> /*for getcwd*/
#include <sys/param.h> /*for MAXPATHLEN*/
#include "tinyxml2.h"
#include "ParseString.h"
#include "str2.h"

#define PaPayExec_Init 0
#define PaPayExec_TradeStart 1
#define PaPayExec_Ready 2
#define PaPayExec_Pay 3
#define PaPayExec_PayBack 4
#define PaPayExec_InitCredit 5

#define Def_string(name_) static char g_sz##name_[] = #name_;
Def_string(params)
Def_string(Init)
Def_string(Tube)
Def_string(Safe)
Def_string(Limit)
Def_string(In)
Def_string(Out)
Def_string(C10)
Def_string(C50)
Def_string(C100)
Def_string(C500)
Def_string(B1000)
Def_string(SUB)
#undef Def_string

static pthread_t m_thread_handle;
static int g_bRun;
static int m_nExec;

static FT_HANDLE g_ftHandle;
static BYTE g_data[0x100];
#if Enable_PaLog
static PaLog *g_msg;
static int g_bPaLog;
#endif /*Enable_PaLog*/

static int g_nErrorCode;
static int g_nPaymentAmount;
static int g_bBV;
static int g_creditBV;

#define SumMode_None 0
#define SumMode_Trade 1 /*Trade中*/
#define SumMode_PayBack 2 /*TradeEndから 払い出し完了まで*/
static int g_CMSumMode;
static int g_BVSumMode;
static std::vector<char> g_folder;

typedef struct tagCData {
	int C10;
	int C50;
	int C100;
	int C500;
} CData;

typedef struct tagCMData {
	CData IN;
	/*つり銭設定可能枚数*/
	CData AMAX, MMAX;
	/*つり銭保有枚数*/
	CData ACUR, MCUR;

	/*つり銭設定可能枚数 (from oct)*/
	CData OUTABLE;

	/*つり銭保有枚数*/
	CData OUT;

	DWORD Status;
	DWORD Error;
	BYTE Version;
	BYTE Code;
} CMData;

typedef struct tagBData {
	int B1K;
	int B2K;
} BData;

typedef struct tagBVData {
	BData IN;
	BData OUTABLE;
	BData STACK;
	BData OUT;

	DWORD Status;
	DWORD Error;
	BYTE Version;
	BYTE Code;
} BVData;

#define CMSTS_InAble 0x01
#define CMSTS_Inventory 0x02
#define CMSTS_OutAble 0x04
#define CMSTS_ReturnLever 0x08
#define CMSTS_OutDone 0x10
#define CMSTS_ClearDone 0x20
#define CMSTS_DisableInventory 0x40
#define CMSTS_ChangeChange 0x80

#define BVSTS_InAble 0x0001
#define BVSTS_Collecting 0x0002
#define BVSTS_NoSubsequent 0x0004
#define BVSTS_OutDone 0x0008
#define BVSTS_ClearDone 0x0010
#define BVSTS_IdentifyProgress 0x0020
#define BVSTS_CollectingProgress 0x0040
#define BVSTS_RefundProgress 0x0080
#define BVSTS_InAble1K 0x0100
#define BVSTS_InAble2K 0x1000
#define BVSTS_PullOut 0x8000

#define CMERR_Generic 0x0001
#define CMERR_Workable 0x0002
#define CMERR_Acepter 0x0008
#define CMERR_EmptySWC10 0x0010
#define CMERR_EmptySWC50 0x0020
#define CMERR_EmptySWC100 0x0040
#define CMERR_EmptySWC500 0x0080
#define CMERR_EmptySW (CMERR_EmptySWC10 | CMERR_EmptySWC50 | CMERR_EmptySWC100 | CMERR_EmptySWC500)
#define CMERR_ReturnLever 0x1000
#define CMERR_Payout 0x2000
#define CMERR_SafetySW 0x4000
#define CMERR_PulseSW 0x8000

#define BVERR_Generic 0x01
#define BVERR_Identify 0x04
#define BVERR_Stacker 0x08
#define BVERR_Jam 0x10
#define BVERR_Payout 0x20
#define BVERR_BoxFull 0x80

static CMData g_dataCM, g_prevCM;
static BVData g_dataBV, g_prevBV;

static int g_INI_SUB;
static int g_TUBE_SUB;
static CData g_CM_INI;
static CData g_CM_TUBE;
static CData g_CM_SAFE;
static CData g_CM_LIM;
static CData g_CM_TIN;
static CData g_CM_TOUT;
//static BData g_BV_SUM;
static BData g_BV_TIN;

static int PaPay_getRemainAmount_();

static void Log_(const char *msg)
{
#if Enable_PaLog
	if( g_msg )
		PaLog_sendMessage( g_msg, msg );
#endif /*Enable_PaLog*/
	fputs(msg, stdout);
	fputc('\n', stdout);
}

/* va_copy is a C99 feature. In C89 implementations, it's sometimes
   available as __va_copy. If not, memcpy() should do the trick. */
#ifndef va_copy
#ifdef __va_copy
#define va_copy __va_copy
#else
#define va_copy(a, b)  memcpy(&(a), &(b), sizeof(va_list))
#endif
#endif

//#define Log printf
static void Log(const char *fmt, ...)
{
	va_list args;
	va_start(args, fmt);

	va_list args_cp;
	va_copy(args_cp, args);
	int len = vsnprintf(NULL, 0, fmt, args_cp);
	va_end(args_cp);

	if( len < 0 )
		len = 4095;

	std::vector<char> buff;
	buff.resize( len + 1 );
	vsnprintf(&buff[0], buff.size(), fmt, args);
	va_end(args);

	Log_( &buff[0] );
}

/////////////////////////////////////////////////////////////////////////////
static const char *makeParamFname(std::vector<char> &buff)
{
	if( g_folder.size() ){
		str2_cpy(buff, &g_folder[0]);
	}
	else{
		buff.resize(MAXPATHLEN);
		getcwd( &buff[0], buff.size() );
	}
	//str2_cpy(buff, getenv("HOME"));
	str2_addDelm( buff );
	str2_cat(buff, "PaPay.xml");
	return &buff[0];
}
#define Def_readInt(name_,value_)\
	if( !strcmp(attr_name, g_sz##name_) ){\
		ParseString::readInt(attr_value, &value_, 1);\
	}
static int loadParam()
{
	std::vector<char> buff;
	FILE *fp = fopen(makeParamFname( buff ), "r");
	if( !fp )
		return 0;

	tinyxml2::XMLDocument doc;
	tinyxml2::XMLError err = doc.LoadFile( fp );
	fclose(fp);
	if( err != tinyxml2::XML_SUCCESS )
		return 0;

	tinyxml2::XMLElement *node;

	node = doc.RootElement();
	if( !node || strcmp(node->Name(), g_szparams) )
		return 0;

	node = node->FirstChildElement();
	while( node ){
		const char *node_name = node->Name();
		//const char *node_value = node->GetText();
		if( !strcmp(node_name, g_szInit) ){
			const tinyxml2::XMLAttribute *attr = node->FirstAttribute();
			while( attr ){
				const char *attr_name = attr->Name();
				const char *attr_value = attr->Value();
				Def_readInt(C10, g_CM_INI.C10)
				else Def_readInt(C50, g_CM_INI.C50)
				else Def_readInt(C100, g_CM_INI.C100)
				else Def_readInt(C500, g_CM_INI.C500)
				else Def_readInt(SUB, g_INI_SUB)
				attr = attr->Next();
			}
		}
		else if( !strcmp(node_name, g_szTube) ){
			const tinyxml2::XMLAttribute *attr = node->FirstAttribute();
			while( attr ){
				const char *attr_name = attr->Name();
				const char *attr_value = attr->Value();
				Def_readInt(C10, g_CM_TUBE.C10)
				else Def_readInt(C50, g_CM_TUBE.C50)
				else Def_readInt(C100, g_CM_TUBE.C100)
				else Def_readInt(C500, g_CM_TUBE.C500)
				else Def_readInt(SUB, g_TUBE_SUB)
				attr = attr->Next();
			}
		}
		else if( !strcmp(node_name, g_szSafe) ){
			const tinyxml2::XMLAttribute *attr = node->FirstAttribute();
			while( attr ){
				const char *attr_name = attr->Name();
				const char *attr_value = attr->Value();
				Def_readInt(C10, g_CM_SAFE.C10)
				else Def_readInt(C50, g_CM_SAFE.C50)
				else Def_readInt(C100, g_CM_SAFE.C100)
				else Def_readInt(C500, g_CM_SAFE.C500)
				attr = attr->Next();
			}
		}
		else if( !strcmp(node_name, g_szLimit) ){
			const tinyxml2::XMLAttribute *attr = node->FirstAttribute();
			while( attr ){
				const char *attr_name = attr->Name();
				const char *attr_value = attr->Value();
				Def_readInt(C10, g_CM_LIM.C10)
				else Def_readInt(C50, g_CM_LIM.C50)
				else Def_readInt(C100, g_CM_LIM.C100)
				else Def_readInt(C500, g_CM_LIM.C500)
				attr = attr->Next();
			}
		}
		else if( !strcmp(node_name, g_szIn) ){
			const tinyxml2::XMLAttribute *attr = node->FirstAttribute();
			while( attr ){
				const char *attr_name = attr->Name();
				const char *attr_value = attr->Value();
				Def_readInt(C10, g_CM_TIN.C10)
				else Def_readInt(C50, g_CM_TIN.C50)
				else Def_readInt(C100, g_CM_TIN.C100)
				else Def_readInt(C500, g_CM_TIN.C500)
				else Def_readInt(B1000, g_BV_TIN.B1K)
				attr = attr->Next();
			}
		}
		else if( !strcmp(node_name, g_szOut) ){
			const tinyxml2::XMLAttribute *attr = node->FirstAttribute();
			while( attr ){
				const char *attr_name = attr->Name();
				const char *attr_value = attr->Value();
				Def_readInt(C10, g_CM_TOUT.C10)
				else Def_readInt(C50, g_CM_TOUT.C50)
				else Def_readInt(C100, g_CM_TOUT.C100)
				else Def_readInt(C500, g_CM_TOUT.C500)
				//else Def_readInt(B1000, nOutB1000)
				attr = attr->Next();
			}
		}
		node = node->NextSiblingElement();
	}

	return 1;
}

/////////////////////////////////////////////////////////////////////////////
static tinyxml2::XMLElement *addElement(tinyxml2::XMLDocument &doc,tinyxml2::XMLNode *parent,const char *name)
{
	tinyxml2::XMLElement *node = doc.NewElement( name );
	parent->InsertEndChild(node);
	return node;
}
static int saveParam()
{
	tinyxml2::XMLDocument doc;
	doc.InsertEndChild( doc.NewDeclaration() );

	tinyxml2::XMLElement *node0 = addElement(doc, &doc, g_szparams);

		tinyxml2::XMLElement *node1;

		node1 = addElement(doc, node0, g_szInit);
		node1->SetAttribute( g_szC10, g_CM_INI.C10 );
		node1->SetAttribute( g_szC50, g_CM_INI.C50 );
		node1->SetAttribute( g_szC100, g_CM_INI.C100 );
		node1->SetAttribute( g_szC500, g_CM_INI.C500 );
		node1->SetAttribute( g_szSUB, g_INI_SUB );

		node1 = addElement(doc, node0, g_szTube);
		node1->SetAttribute( g_szC10, g_CM_TUBE.C10 );
		node1->SetAttribute( g_szC50, g_CM_TUBE.C50 );
		node1->SetAttribute( g_szC100, g_CM_TUBE.C100 );
		node1->SetAttribute( g_szC500, g_CM_TUBE.C500 );
		node1->SetAttribute( g_szSUB, g_TUBE_SUB );

		node1 = addElement(doc, node0, g_szSafe);
		node1->SetAttribute( g_szC10, g_CM_SAFE.C10 );
		node1->SetAttribute( g_szC50, g_CM_SAFE.C50 );
		node1->SetAttribute( g_szC100, g_CM_SAFE.C100 );
		node1->SetAttribute( g_szC500, g_CM_SAFE.C500 );

		node1 = addElement(doc, node0, g_szLimit);
		node1->SetAttribute( g_szC10, g_CM_LIM.C10 );
		node1->SetAttribute( g_szC50, g_CM_LIM.C50 );
		node1->SetAttribute( g_szC100, g_CM_LIM.C100 );
		node1->SetAttribute( g_szC500, g_CM_LIM.C500 );

		node1 = addElement(doc, node0, g_szIn);
		node1->SetAttribute( g_szC10, g_CM_TIN.C10 );
		node1->SetAttribute( g_szC50, g_CM_TIN.C50 );
		node1->SetAttribute( g_szC100, g_CM_TIN.C100 );
		node1->SetAttribute( g_szC500, g_CM_TIN.C500 );
		node1->SetAttribute( g_szB1000, g_BV_TIN.B1K );

		node1 = addElement(doc, node0, g_szOut);
		node1->SetAttribute( g_szC10, g_CM_TOUT.C10 );
		node1->SetAttribute( g_szC50, g_CM_TOUT.C50 );
		node1->SetAttribute( g_szC100, g_CM_TOUT.C100 );
		node1->SetAttribute( g_szC500, g_CM_TOUT.C500 );
		//node1->SetAttribute( g_szB1000, nOutB1000 );

	std::vector<char> buff;
	FILE *fp = fopen(makeParamFname( buff ), "wb");
	if( !fp )
		return 0;
	doc.SaveFile( fp );
	fclose(fp);

	return 1;
}

/////////////////////////////////////////////////////////////////////////////
static FT_HANDLE OpenComPort(void)
{
	FT_HANDLE ftHandle = NULL;
	FT_STATUS ftStatus;
	ftStatus = FT_SetVIDPID( 0x16c9, 0x1403 );
	if (!FT_SUCCESS(ftStatus)){
		Log("FT_SetVIDPID failed");
		return NULL;
	}

	// FTポートオープン
	ftStatus = FT_OpenEx((PVOID)"OCT CBEZ-Pro V4",FT_OPEN_BY_DESCRIPTION,&ftHandle);
	if (!FT_SUCCESS(ftStatus)){
		Log("FT_OpenEx failed");
		return NULL;
	}
	FT_ResetDevice(ftHandle);

	// FTポート初期化
	ftStatus=FT_SetBaudRate(ftHandle, 38400 );
	if( !FT_SUCCESS(ftStatus) ){
		Log("FT_SetBaudRate failed");
		goto close;
	}
	ftStatus=FT_SetDataCharacteristics(
		ftHandle, FT_BITS_8, FT_STOP_BITS_1, FT_PARITY_NONE );
	if( !FT_SUCCESS(ftStatus) ){
		Log("FT_SetDataCharacteristics failed");
		goto close;
	}

	ftStatus=FT_SetFlowControl(
		ftHandle, FT_FLOW_NONE, NULL, NULL );
	if( !FT_SUCCESS(ftStatus) ){
		Log("FT_SetFlowControl failed");
		goto close;
	}

	ftStatus=FT_SetChars(
		ftHandle, 0, 0, 0, 0 );
	if( !FT_SUCCESS(ftStatus) ){
		Log("FT_SetChars failed");
		goto close;
	}

	FT_SetTimeouts( ftHandle, 500, 500 );
	ftStatus=FT_Purge( ftHandle, FT_PURGE_TX|FT_PURGE_RX );
	if( !FT_SUCCESS(ftStatus) ){
		Log("FT_Purge failed");
		goto close;
	}
	return ftHandle;

close:
	if( ftHandle!=NULL )
	{
		FT_Close(ftHandle);
		ftHandle=NULL;
	}

	return NULL;
}

/////////////////////////////////////////////////////////////////////////////
static int CBEZTxRx(BYTE CMD, int *SIZE, BYTE *DATA)
{
	FT_STATUS ftStatus;
	BYTE TxData[0x100];
	BYTE RxData[0x100];
	BYTE TxSize=0;
	BYTE RxSize=0;

	DWORD dwRead;
	DWORD dwWritten;

	BYTE fcc,ack;
	int i=0;

	// 送信コマンドフレーム生成
	TxData[0]=CMD;
	TxData[1]=~CMD;

	if( SIZE!=NULL && DATA!=NULL && *SIZE!=0 )
	{
		// 送信データフレーム生成
		int bc;
		bc=*SIZE;

		TxData[2] = (BYTE)bc;
		fcc = (BYTE)bc;
		for(i = 0; i < bc; i++)
		{
			TxData[3+i]=DATA[i];
			fcc^=DATA[i];
		}
		TxData[3+i]=fcc;
		TxSize=i+4;
	}
	else
		TxSize=2;

	// 受信バッファをダミーリード
	// バッファパージ
	ftStatus=FT_Purge( g_ftHandle, FT_PURGE_TX|FT_PURGE_RX );
	if( !FT_SUCCESS(ftStatus) )
		return(-1);

	// コマンド発行
	ftStatus=FT_Write(g_ftHandle, TxData, TxSize, &dwWritten);
	if( !FT_SUCCESS(ftStatus) )
		return(-2);

	// 応答確認
	ftStatus=FT_Read(g_ftHandle, &ack, 1, &dwRead);
	if( !FT_SUCCESS(ftStatus) )
		return(-3);
	if( dwRead!=1 )
		return(-4);		// 無応答

	if( (CMD&0x07)==0x01 )
	{
		if( ack!=0x11 && ack!=0x33 )
			return(ack);	// 応答データフレームなし
	}
	else
	{
		if( ack!=0x22 && ack!=0x33 )
			return(ack);	// 応答データフレームなし
	}

	// 応答データフレーム受信
	ftStatus=FT_Read(g_ftHandle, &RxSize, 1, &dwRead);
	if( !FT_SUCCESS(ftStatus) )
		return(-5);
	if( dwRead!=1 )
		return(-6);		// 無応答

	ftStatus=FT_Read(g_ftHandle, &RxData, RxSize+1, &dwRead);
	if( !FT_SUCCESS(ftStatus) )
		return(-7);
	if( dwRead!=(RxSize+1) )
		return(-8);		// 応答異常

	if( SIZE==NULL || DATA==NULL )
		return(ack);	// 応答データフレーム無視

	// FCCチェック
	fcc = RxSize;
	for(i=0;i<RxSize;i++)
	{
		DATA[i]=RxData[i];
		fcc^=RxData[i];
	}
	*SIZE=RxSize;
	if( fcc!=RxData[i] )
		return(-9);		// FCC不一致

	return(ack);
}

/////////////////////////////////////////////////////////////////////////////
static int CheckCBEZ(void)
{
	int result;
	int size = 0;
	BYTE *data = g_data;

	// CBEZへ スタンバイコマンド発行
	result = CBEZTxRx( 0xF0, NULL, NULL );
	if( result != 0x11 ){
		Log_("CBEZが見つかりません.");
		return 0;
	}

	// CBEZへ 一括要求コマンド発行
	size = 0;
	result = CBEZTxRx( 0xF1, &size, data );

	Log_("CBEZと接続しました.");
	Log_( (char *)&data[23] );
	return 1;
}

/////////////////////////////////////////////////////////////////////////////
static int updateCM(const BYTE *data,int size);
static int StandbyCM(void)
{
	int result;
	int size = 0;
	BYTE *data = g_data;

	memset(&g_dataCM, 0, sizeof(g_dataCM));
	g_prevCM = g_dataCM;
	g_CMSumMode = SumMode_None;

	// C/Mへ スタンバイコマンド発行
	result = CBEZTxRx( 0x60, NULL, NULL );
	if( result != 0x11 ){
		Log_("C/Mが準備できていません.#1");
		return 0;
	}

	// C/Mへ 一括要求コマンド発行
	result = CBEZTxRx( 0x61, &size, data ); //一括要求
	if( result != 0x11 && result != 0x33 ){
		Log_("C/Mが準備できていません.#2");
		return 0;
	}
	updateCM( data, size );

	Log_("C/Mの接続を確認しました.");
	return 1;
}

/////////////////////////////////////////////////////////////////////////////
static int updateBV(const BYTE *data,int size);
static int StandbyBV(void)
{
	int result;
	int size = 0;
	BYTE *data = g_data;

	memset(&g_dataBV, 0, sizeof(g_dataBV));
	g_prevBV = g_dataBV;
	g_creditBV = 0;
	g_BVSumMode = SumMode_None;

	// B/Vへ スタンバイコマンド発行
	result = CBEZTxRx( 0x58, NULL, NULL );
	if( result != 0x11 ){
		Log_("B/Vが準備できていません.");
		return 0;
	}

	// B/Vへ 一括要求コマンド発行
	result = CBEZTxRx( 0x59, &size, data ); //一括要求
	if( result!=0x11 && result!=0x33 ){
		Log_("B/Vが準備できていません.");
		return 0;
	}
	updateBV( data, size );

	Log_("B/Vの接続を確認しました.");
	return 1;
}

/////////////////////////////////////////////////////////////////////////////
static int calcBCD(int data)
{
	int value = ((data>>4) & 0x0F) * 10 + (data & 0x0F);
	return value;
}
static int calcBCD2(int data1,int data2)
{
	int value = ((data1>>4) & 0x0F) * 10 + (data1 & 0x0F) +
		((data2>>4) & 0x0F) * 1000 + (data2 & 0x0F) * 100;
	return value;
}
static void calcCData(const BYTE *data,CData &cdata)
{
	cdata.C10 = calcBCD( data[0] );
	cdata.C50 = calcBCD( data[1] );
	cdata.C100 = calcBCD( data[2] );
	cdata.C500 = calcBCD( data[3] );
}
static void calcCData2(const BYTE *data,CData &cdata)
{
	cdata.C10 = calcBCD2( data[0], data[1] );
	cdata.C50 = calcBCD2( data[2], data[3] );
	cdata.C100 = calcBCD2( data[4], data[5] );
	cdata.C500 = calcBCD2( data[6], data[7] );
}
static void clear(CData &dst)
{
	dst.C10 = 0;
	dst.C50 = 0;
	dst.C100 = 0;
	dst.C500 = 0;
}
static void add(CData &dst,const CData &src)
{
	dst.C10 += src.C10;
	dst.C50 += src.C50;
	dst.C100 += src.C100;
	dst.C500 += src.C500;
}
static void sub(CData &dst,const CData &src)
{
	dst.C10 -= src.C10;
	dst.C50 -= src.C50;
	dst.C100 -= src.C100;
	dst.C500 -= src.C500;
}

static void chkBit(const char *name,int change,int data,int bit)
{
	if( change & bit )
		Log("  %s: %d", name, (data & bit)? 1: 0);
}

static void printCData(const char *title,const CData &cdata)
{
	Log("%s C10:%d C50:%d C100:%d C500:%d", title, cdata.C10, cdata.C50, cdata.C100, cdata.C500);
}
#define Def_updateCData(name_,text_)\
	if( memcmp(&g_dataCM.name_, &g_prevCM.name_, sizeof(CData)) ){\
		printCData(text_, g_dataCM.name_);\
		g_prevCM.name_ = g_dataCM.name_;\
	}
#define Def_updateCMSts(name_,text_)\
	chkBit(text_, change, g_dataCM.Status, CMSTS_##name_);

#define Def_updateCMErr(name_,text_)\
	chkBit(text_, change, g_dataCM.Error, CMERR_##name_);

static int updateCM(const BYTE *data,int size)
{
	int update_credit = 0;
	const BYTE *p = data;
	while( size >= 2 ){
		int bc = p[0];
		int dc = p[1];
		switch( dc ){
		case 0x06:
			calcCData(p+2, g_dataCM.AMAX );
			calcCData2(p+6, g_dataCM.MMAX );

			Def_updateCData(AMAX, "つり銭設定可能枚数 自動")
			Def_updateCData(MMAX, "つり銭設定可能枚数 手動")
			break;
		case 0x07:
			calcCData(p+2, g_dataCM.ACUR );
			calcCData2(p+6, g_dataCM.MCUR );
			Def_updateCData(ACUR, "つり銭保有枚数 自動")
			Def_updateCData(MCUR, "つり銭保有枚数 手動")
			break;
		case 0x08:{
			/* 本データは投入金クリア命令でクリアされます */
			calcCData(p+2, g_dataCM.IN );
			//Def_updateCData(g_dataCM.IN, g_prevCM.IN, "投入コイン枚数")
			if( memcmp(&g_dataCM.IN, &g_prevCM.IN, sizeof(CData)) ){
				printCData("投入コイン枚数", g_dataCM.IN);
				g_prevCM.IN = g_dataCM.IN;
				update_credit = 1;
			}
			break;}
		case 0x09:
			calcCData(p+2, g_dataCM.OUTABLE );
			Def_updateCData(OUTABLE, "つり銭払い出し可能枚数")
			break;

		case 0x0A:
			calcCData(p+2, g_dataCM.OUT );
			Def_updateCData(OUT, "払い出し枚数")
			break;
		case 0x0B:{
			g_dataCM.Status = p[2];
			int change = g_dataCM.Status ^ g_prevCM.Status;
			if( change ){
				//Log("C/M状態 (%X)", change);
				Log_("C/M状態");
				Def_updateCMSts(InAble, "受け入れ可能")
				Def_updateCMSts(Inventory, "インベントリ中")
				Def_updateCMSts(OutAble, "つり銭払い出し可能")
				Def_updateCMSts(ReturnLever, "返却スイッチ")
				Def_updateCMSts(OutDone, "払い出し終了")
				Def_updateCMSts(ClearDone, "クリア済")
				Def_updateCMSts(DisableInventory, "インベントリ動作禁止")
				Def_updateCMSts(ChangeChange, "つり銭合わせ")
				g_prevCM.Status = g_dataCM.Status;
				if( (change & CMSTS_OutDone) && (g_dataCM.Status & CMSTS_OutDone) ){
					/* 払い出しを適用 */
					add( g_CM_TOUT, g_dataCM.OUT );

					int n = g_dataCM.OUT.C100;
#if Enable_NewTubeCount
					/* main>13の場合mainから引く */
					while( n ){
						if( g_CM_TUBE.C100 > 13 ){
							g_CM_TUBE.C100--;
							n--;
						}
						else
							break;
					}
					if( n && g_TUBE_SUB > 0 ){
						/* 残りはSUBTUBEから出す */
						int sn = n;
						if( sn > g_TUBE_SUB )
							sn = g_TUBE_SUB;
						g_TUBE_SUB -= sn;
						n -= sn;
					}
					if( n ){
						/* sub=0 の場合mainから引く */
						g_CM_TUBE.C100 -= n;
					}
#else
					if( g_TUBE_SUB > 0 ){
						/* SUBTUBEから優先して出す */
						int sn = n;
						if( sn > g_TUBE_SUB )
							sn = g_TUBE_SUB;
						g_TUBE_SUB -= sn;
						n -= sn;
					}
					g_CM_TUBE.C100 -= n;
#endif /*Enable_NewTubeCount*/

					g_CM_TUBE.C10 -= g_dataCM.OUT.C10;
					g_CM_TUBE.C50 -= g_dataCM.OUT.C50;
					g_CM_TUBE.C500 -= g_dataCM.OUT.C500;

#if Enable_DebugLog
					Log("MAIN C10:%d C50:%d C100:%d C500:%d SUB::%d", g_CM_TUBE.C10, g_CM_TUBE.C50, g_CM_TUBE.C100, g_CM_TUBE.C500, g_TUBE_SUB);
#endif /*Enable_DebugLog*/
				}
				if( (change & CMSTS_ClearDone) && (g_dataCM.Status & CMSTS_ClearDone) ){
					g_CMSumMode = SumMode_None;
				}
			}
			break;}
		case 0x0C:{
			g_dataCM.Error = p[2] | ((int)p[3]<<8) | ((int)p[4]<<16);
			int change = g_dataCM.Error ^ g_prevCM.Error;
			if( change ){
				Log_("C/M異常");
				Def_updateCMErr(Generic, "代表異常")
				Def_updateCMErr(Workable, "動作可")
				Def_updateCMErr(Acepter, "アクセプター異常")

				if( g_dataCM.Error & CMERR_EmptySW ){
					Log_("エンプティスイッチ異常");
					Def_updateCMErr(EmptySWC10, "10円")
					Def_updateCMErr(EmptySWC50, "50円")
					Def_updateCMErr(EmptySWC100, "100円")
					Def_updateCMErr(EmptySWC500, "500円")
				}
				Def_updateCMErr(ReturnLever, "返却スイッチ異常")
				Def_updateCMErr(Payout, "コイン払い出し不良")
				Def_updateCMErr(SafetySW, "セーフティスイッチ異常")
				Def_updateCMErr(PulseSW, "パルススイッチ異常")
				g_prevCM.Error = g_dataCM.Error;
			}
			break;}
		case 0x0D:
			g_dataCM.Version = p[2];
			g_dataCM.Code = p[3];
			if( g_dataCM.Version != g_prevCM.Version ){
				Log("CM:Version: %02X", g_dataCM.Version);
				g_prevCM.Version = g_dataCM.Version;
			}
			if( g_dataCM.Code != g_prevCM.Code ){
				Log("CM:Code: %02X", g_dataCM.Code);
				g_prevCM.Code = g_dataCM.Code;
			}
			break;
		case 0x18:
			//Log_("メダル投入枚数");
			break;
		case 0x19:
			//Log_("メダルつり枚数");
			break;
		case 0x1A:
			//Log_("メダル払出枚数");
			break;
		case 0x1B:
			//Log_("メダル受入可能枚数");
			break;
		}
		p += (bc+1);
		size -= (bc+1);
	}
	return update_credit;
}
#undef Def_updateCData
#undef Def_updateCMSts
#undef Def_updateCMErr

/////////////////////////////////////////////////////////////////////////////
#define Def_updateBVSts(name_,text_)\
	chkBit(text_, change, g_dataBV.Status, BVSTS_##name_);

#define Def_updateBVErr(name_,text_)\
	chkBit(text_, change, g_dataBV.Error, BVERR_##name_);
static int updateBV(const BYTE *data,int size)
{
	const BYTE *p = data;
	int update_credit = 0;

	while( size >= 2 ){
		int bc = p[0];
		int dc = p[1];
		switch( dc ){
		case 0x18:{
			/* 挿入紙幣の合計枚数 */
			g_dataBV.IN.B1K = calcBCD( p[2] );
			int creditBV = g_dataBV.IN.B1K + g_dataBV.STACK.B1K;
			if( creditBV != g_creditBV ){
				g_creditBV = creditBV;
				Log("挿入紙幣枚数: %d (IN=%d STACK=%d)", g_creditBV, g_dataBV.IN.B1K, g_dataBV.STACK.B1K);
				update_credit = 1;
			}
			break;}
		case 0x19:
			/* つり札として払い出し可能な枚数 */
			g_dataBV.OUTABLE.B1K = calcBCD( p[2] );
			if( g_dataBV.OUTABLE.B1K != g_prevBV.OUTABLE.B1K ){
				Log("つり札枚数: %d", g_dataBV.OUTABLE.B1K);
				g_prevBV.OUTABLE.B1K = g_dataBV.OUTABLE.B1K;
			}
			break;
		case 0x1A:
			/* 払い出し合計枚数 */
			g_dataBV.OUT.B1K = calcBCD( p[2] );
			if( g_dataBV.OUT.B1K != g_prevBV.OUT.B1K ){
				Log("払い出し金額: %d", g_dataBV.OUT.B1K);
				g_prevBV.OUT.B1K = g_dataBV.OUT.B1K;
			}
			break;
		case 0x1B:{
			g_dataBV.Status = p[2] | ((int)p[3]<<8) | ((int)p[4]<<16);
			int change = g_dataBV.Status ^ g_prevBV.Status;
			if( change ){
				//Log("B/V状態 (%X)", change);
				Log_("B/V状態");
				Def_updateBVSts(InAble, "受け入れ可能")
				Def_updateBVSts(Collecting, "紙幣回収中")
				Def_updateBVSts(NoSubsequent, "後続金無し")
				Def_updateBVSts(OutDone, "払い出し終了")
				Def_updateBVSts(ClearDone, "クリア済")
				Def_updateBVSts(IdentifyProgress, "識別動作中")
				Def_updateBVSts(CollectingProgress, "収金動作中")
				Def_updateBVSts(RefundProgress, "返金動作中")
				Def_updateBVSts(InAble1K, "1000円 受入れ")
				Def_updateBVSts(InAble2K, "2000円 受入れ")
				Def_updateBVSts(PullOut, "引き抜き")
				g_prevBV.Status = g_dataBV.Status;
				//if( (change & BVSTS_OutDone) && (g_dataBV.Status & BVSTS_OutDone) ){
				//	g_dataBV.SUM.B1K -= g_creditBV;
				//}
				if( (change & BVSTS_ClearDone) && (g_dataBV.Status & BVSTS_ClearDone) ){
					g_BVSumMode = SumMode_None;
				}
			}
			break;}
		case 0x1C:{
			g_dataBV.Error = p[2] | ((int)p[3]<<8);
			int change = g_dataBV.Error ^ g_prevBV.Error;
			if( change ){
				Log_("B/V異常");
				Def_updateBVErr(Generic, "代表異常")
				Def_updateBVErr(Identify, "識別部異常")
				Def_updateBVErr(Stacker, "スタッカー異常")
				Def_updateBVErr(Jam, "札詰り")
				Def_updateBVErr(Payout, "紙幣払い出し異常")
				Def_updateBVErr(BoxFull, "金庫満杯")
				g_prevBV.Error = g_dataBV.Error;
			}
			break;}
		case 0x1D:{
			g_dataBV.Version = p[2];
			g_dataBV.Code = p[3];
			if( g_dataBV.Version != g_prevBV.Version ){
				Log("BV:Version: %02X", g_dataBV.Version);
				g_prevBV.Version = g_dataBV.Version;
			}
			if( g_dataBV.Code != g_prevBV.Code ){
				Log("BV:Code: %02X", g_dataBV.Code);
				g_prevBV.Code = g_dataBV.Code;
			}
			break;}
		case 0x1E:
			//Log_("ギフト券");
			break;
		}
		p += (bc+1);
		size -= (bc+1);
	}
	return update_credit;
}
#undef Def_updateBVSts
#undef Def_updateBVErr

/////////////////////////////////////////////////////////////////////////////
static void PaPay_idle_()
{
	int result;
	int size = 0;
	BYTE *data = g_data;
	int update_credit = 0;

	/*C/M------------------------------------------*/
	size = 0;
	result = CBEZTxRx( 0x62, &size, data ); //入力要求
	if( result != 0x11 ){
		size = 0;
		result = CBEZTxRx( 0x61, &size, data ); //一括要求
		update_credit = updateCM( data, size );
	}

	if( g_bBV ){
		/*B/V------------------------------------------*/
		result = CBEZTxRx( 0x5A, &size, data ); //入力要求
		if( result != 0x11 ){
			size = 0;
			result = CBEZTxRx( 0x59, &size, data ); //一括要求
			update_credit = updateBV( data, size );
		}
	}

	// 金額更新
	if( update_credit ){
		Log("投入金額: %d円", PaPay_getRemainAmount_());

		// buzz
		data[0] = 0x75; /*ブザー操作指示*/
		data[1] = 0x10;
		data[2] = 0x20;
		data[3] = 0x30;
		data[4] = 0x20;
		size = 5;
		result = CBEZTxRx( 0xF3, &size, data ); //11110 011=3
	}

	if( g_bBV ){
		if( g_dataBV.IN.B1K != 0 && (g_dataBV.Status & BVSTS_IdentifyProgress) ) /*識別動作中?*/
		{
			// 連続紙幣受け入れ

			// 紙幣受け入れ禁止指示
			data[0] = 0x10;
			data[1] = 0x00;
			data[2] = 0x00;
			size = 3;
			result = CBEZTxRx( 0x5B, &size, data ); //出力司令
			do{
				// 後続金なしフラグチェック
				size = 0;
				result = CBEZTxRx( 0x59, &size, data ); //一括要求
				updateBV( data, size );
			} while( (g_dataBV.Status & BVSTS_NoSubsequent) == 0 );

			// 投入金クリア
			data[0] = 0x10;
			data[1] = 0x02;
			data[2] = 0x00;
			size = 3;
			result = CBEZTxRx( 0x5B, &size, data ); //出力司令
			do{
				// クリア済みチェック
				size = 0;
				result = CBEZTxRx( 0x59, &size, data ); //一括要求
				updateBV( data, size );
			} while( (g_dataBV.Status & BVSTS_ClearDone) == 0 );

			g_dataBV.IN.B1K = 0;
			g_dataBV.STACK.B1K++;

			// 紙幣受け入れ指示
			data[0] = 0x10;
			data[1] = 0x21;
			data[2] = 0x00;
			size=3;
			result = CBEZTxRx( 0x5B, &size, data ); //出力司令
		}
	}
}

/////////////////////////////////////////////////////////////////////////////
static int PaPay_getRemainAmount_()
{
	int nRemainAmount = (g_dataCM.IN.C10 * 10) + (g_dataCM.IN.C50 * 50) + (g_dataCM.IN.C100 * 100) + (g_dataCM.IN.C500 * 500);
	if( g_bBV ){
		nRemainAmount += (g_creditBV * 1000);
	}
	return nRemainAmount;
}
static int PaPay_isBusy_()
{
	if( m_nExec != PaPayExec_Ready )
		return 1;
	//if( !(g_dataCM.Status & CMSTS_InAble) ) /*硬貨受け入れ不可?*/
	//	return 1;
	if( g_dataCM.Status & CMSTS_Inventory ) /*インベントリ中?*/
		return 1;
	if( g_dataCM.Error & CMERR_Generic ) /*代表異常?*/
		return 1;
	if( g_bBV ){
		//if( !(g_dataBV.Status & BVSTS_InAble) ) /*紙幣受入れ不可?*/
		//	return 1;
		if( g_dataBV.Error & BVERR_Generic ) /*代表異常?*/
			return 1;
	}
	return 0;
}
static int PaPay_isError_()
{
	if( g_dataCM.Error & CMERR_Generic ) /*代表異常?*/
		return 1;
	if( g_bBV ){
		if( g_dataBV.Error & BVERR_Generic ) /*代表異常?*/
			return 1;
	}
	return 0;
}
static const char *PaPay_getErrorString_()
{
	if( g_dataCM.Error & CMERR_Generic )
		return "CM:代表異常";
	if( g_dataCM.Error & CMERR_Workable )
		return "CM:動作可";
	if( g_dataCM.Error & CMERR_Acepter )
		return "CM:アクセプター異常";
	if( g_dataCM.Error & CMERR_EmptySWC10 )
		return "CM:エンプティスイッチ異常(10円)";
	if( g_dataCM.Error & CMERR_EmptySWC50 )
		return "CM:エンプティスイッチ異常(50円)";
	if( g_dataCM.Error & CMERR_EmptySWC100 )
		return "CM:エンプティスイッチ異常(100円)";
	if( g_dataCM.Error & CMERR_EmptySWC500 )
		return "CM:エンプティスイッチ異常(500円)";
	if( g_dataCM.Error & CMERR_ReturnLever )
		return "CM:返却スイッチ異常";
	if( g_dataCM.Error & CMERR_Payout )
		return "CM:コイン払い出し不良";
	if( g_dataCM.Error & CMERR_SafetySW )
		return "CM:セーフティスイッチ異常";
	if( g_dataCM.Error & CMERR_PulseSW )
		return "CM:パルススイッチ異常";

	if( g_bBV ){
		if( g_dataBV.Error & BVERR_Generic )
			return "BV:代表異常";
		if( g_dataBV.Error & BVERR_Identify )
			return "BV:識別部異常";
		if( g_dataBV.Error & BVERR_Stacker )
			return "BV:スタッカー異常";
		if( g_dataBV.Error & BVERR_Jam )
			return "BV:札詰り";
		if( g_dataBV.Error & BVERR_Payout )
			return "BV:紙幣払い出し異常";
		if( g_dataBV.Error & BVERR_BoxFull )
			return "BV:金庫満杯";
	}
	return "";
}
/*
	指定金額を返却
*/

/* 制限を超えた場合 金庫に移動 */
#define Def_chkOverFlow(name_)\
	if( g_CM_TUBE.name_ >= g_CM_LIM.name_ ){\
		g_CM_TUBE.name_ -= g_CM_LIM.name_;\
		g_CM_SAFE.name_ += g_CM_LIM.name_;\
	}

static int PaPay_payOut_(int payout)
{
	int result;
	int size = 0;
	BYTE *data = g_data;
	int BV_payout = 0;

	/* 入金を適用 */
	add( g_CM_TIN, g_dataCM.IN );

	add( g_CM_TUBE, g_dataCM.IN );
	Def_chkOverFlow(C10)
	Def_chkOverFlow(C50)
	Def_chkOverFlow(C100)
	Def_chkOverFlow(C500)

	g_BV_TIN.B1K += g_creditBV;

	g_CMSumMode = SumMode_PayBack;
	g_BVSumMode = SumMode_PayBack;

	// 硬貨受け入れ禁止指示
	data[0] = 0x00; /*コインメック コントロール*/
	data[1] = 0x00; /*CREM OFF*/
	size = 2;
	result = CBEZTxRx( 0x63, &size, data ); //出力指令

	if( g_bBV ){
		// 紙幣受け入れ禁止指示
		data[0]=0x10;
		data[1]=0x00;
		data[2]=0x00;
		size=3;
		result = CBEZTxRx( 0x5B, &size, data ); //出力司令

		do{
			// 後続金なしフラグチェック
			size = 0;
			result = CBEZTxRx( 0x59, &size, data ); //一括要求
			updateBV( data, size );
		} while( (g_dataBV.Status & BVSTS_NoSubsequent)==0 );
	}

	if( g_bBV ){
		/* 1000円札が入っている & お釣りが1000円を超えている場合 1000円返却 */
		if( g_creditBV != 0 )
		{
			if( payout >= 1000 ){
				payout -= 1000;
				BV_payout = 1;
			}
		}
	}

	if( payout ){
		// 払い出し可能フラグチェック
		do{
			size = 0;
			result = CBEZTxRx( 0x61, &size, data ); //一括要求
			updateCM( data, size );
		} while( (g_dataCM.Status & CMSTS_OutAble)==0 );

		// 返金
		data[0] = 0x01; /*返金金額*/
		data[1] = ((payout/10)%10)<<4;
		data[2] = (((payout/1000)%10)<<4) | ((payout/100)%10);
		data[3] = ((payout/10000)%10);
		size = 4;
		result = CBEZTxRx( 0x63, &size, data ); //出力指令

		// 払い出し完了フラグチェック
		do{
			size = 0;
			result = CBEZTxRx( 0x61, &size, data ); //一括要求
			updateCM( data, size );
		} while( (g_dataCM.Status & CMSTS_OutDone)==0 );
	}

	if( g_bBV ){
		if( BV_payout ){
			// 返金
			data[0]=0x11;
			data[1]=0x00;
			data[2]=0x10;
			data[3]=0x00;
			data[4]=0x00;
			size = 5;
			result = CBEZTxRx( 0x5B, &size, data ); //出力司令
		}
		g_creditBV = 0;
	}

	// 決済(投入金クリア)
	data[0] = 0x00; /*コインメック制御*/
	data[1] = 0x02; /*CREM OFF & 投入金クリア */
	size = 2;
	result = CBEZTxRx( 0x63, &size, data ); //出力指令
	do{
		// クリア済みチェック
		size = 0;
		result = CBEZTxRx( 0x61, &size, data ); //一括要求
		updateCM( data, size );
	} while( (g_dataCM.Status & CMSTS_ClearDone)==0 );

	if( g_bBV ){
		// 決済
		data[0] = 0x10;
		data[1] = 0x02;
		data[2] = 0x00;
		size = 3;
		result = CBEZTxRx( 0x5B, &size, data ); //出力司令
		do{
			// クリア済みチェック
			size = 0;
			result = CBEZTxRx( 0x59, &size, data ); //一括要求
			updateBV( data, size );
		} while( (g_dataBV.Status & BVSTS_ClearDone)==0 );
	}

	return 1;
}

static int PaPay_tradeStart_()
{
	int result;
	int size = 0;
	BYTE *data = g_data;

	g_nErrorCode = 0;
	g_nPaymentAmount = 0;

#if 1
	/* クリア(ビルバリのデータが残ってしまう問題用) */
	g_dataBV.IN.B1K = 0;
	g_dataBV.STACK.B1K = 0;
	g_creditBV = 0;
#endif
	g_CMSumMode = SumMode_Trade;
	g_BVSumMode = SumMode_Trade;

	// 硬貨受け入れ指示
	data[0] = 0x00; /*コインメック制御*/
	data[1] = 0x01; /*CREM ON*/
	/*
	CREM ON:
		全金種の受入れを可能とします。 
		ただし､コインメックが次の状態にある場合を除きます｡ 
		a. 投入コインにより枚数制限に達した時 
		b. つり銭払い出し中 
		c. インベントリ動作中 
		d. 特定故障発生時 
		e. 返却操作スイッチ ON 時 
		f. 電源投入時(スタート時) 
	*/
	size = 2;
	result = CBEZTxRx( 0x63, &size, data ); //出力指令

	if( g_bBV ){
		// 紙幣受け入れ指示
		data[0] = 0x10;
		data[1] = 0x21;
		data[2] = 0x00;
		size = 3;
		result = CBEZTxRx( 0x5B, &size, data ); //出力司令
	}

	return 1;
}

/////////////////////////////////////////////////////////////////////////////
static int PaPay_open_()
{
	// USBポートオープン
	g_ftHandle = OpenComPort();
	if( !g_ftHandle )
		return 0;

	// CBEZ存在確認
	if( !CheckCBEZ() )
		goto EXIT;

	// C/Mスタンバイ
	if( !StandbyCM() )
		goto EXIT;

	// B/Vスタンバイ
	if( StandbyBV() )
		g_bBV = 1;

	return 1;

EXIT:
	if( g_ftHandle ){
		FT_Close( g_ftHandle );
		g_ftHandle = NULL;
	}
	return 0;
}
static void PaPay_close_()
{
	if( g_ftHandle ){
		int result;
		int size = 0;
		BYTE *data = g_data;

		// SYN継続停止
		data[0] = 0x70; /*CBEZ コントロール*/
		data[1] = 0x02; /*SYN 信号を直ちに停止*/
		size = 2;
		result = CBEZTxRx( 0xF3, &size, data );

		FT_Close( g_ftHandle );
		g_ftHandle = NULL;
	}
}
/////////////////////////////////////////////////////////////////////////////
static void *thread_func(void *inst)
{
	if( PaPay_open_() ){
		m_nExec = PaPayExec_Ready;
		int ret;
		while( g_bRun ){
			PaPay_idle_();
			if( m_nExec != PaPayExec_Ready ){
				ret = 0;
				switch( m_nExec ){
				case PaPayExec_TradeStart:
					ret = PaPay_tradeStart_();
					break;
				case PaPayExec_Pay:{
					int nRemainAmount = PaPay_getRemainAmount_();
					if( nRemainAmount >= g_nPaymentAmount ){
						int payout = nRemainAmount - g_nPaymentAmount;
						ret = PaPay_payOut_( payout );
					}
					break;}
				case PaPayExec_PayBack:{
					int nRemainAmount = PaPay_getRemainAmount_();
					ret = PaPay_payOut_( nRemainAmount );
					break;}
				case PaPayExec_InitCredit:{
					clear( g_CM_TIN );
					clear( g_CM_TOUT );
					clear( g_CM_SAFE );
					g_CM_TUBE = g_CM_INI;
					g_TUBE_SUB = g_INI_SUB;
					g_BV_TIN.B1K = 0;
					break;}
				}
				m_nExec = PaPayExec_Ready;
			}
		}
		m_nExec = PaPayExec_Init;
		PaPay_close_();
	}
	return NULL;
}

/////////////////////////////////////////////////////////////////////////////
#ifdef __cplusplus
extern "C" {
#endif
int PaPay_start()
{
	loadParam();

	m_nExec = PaPayExec_Init;
	g_bRun = 1;
	pthread_create(&m_thread_handle, NULL, thread_func, /*&app*/NULL);
	return 0;
}
int PaPay_end()
{
	g_bRun = 0;
	pthread_join(m_thread_handle, NULL);
	m_thread_handle = NULL;

	saveParam();

#if Enable_PaLog
	if( g_msg ){
		PaLog_destroy( g_msg );
		g_msg = NULL;
	}
	if( g_bPaLog ){
		PaLog_term();
		g_bPaLog = 0;
	}
#endif /*Enable_PaLog*/

	return 0;
}

#define Def_getCSUM(type_)\
	if( !strcmp(name, "SUM" #type_) ){\
		ret = g_CM_INI.type_;\
		ret += g_CM_TIN.type_;\
		ret -= g_CM_TOUT.type_;\
	}
#define Def_getCVal(data_,type_)\
	if( !strcmp(name, #data_ #type_) ){\
		ret = g_CM_##data_.type_;\
	}

int PaPay_getInt(const char *name)
{
	//if( !g_ftHandle )
	//	return 0;

	int ret = 0;
	if( !strcmp(name, "Busy") )
		ret = PaPay_isBusy_();
	else if( !strcmp(name, "Error") )
		ret = PaPay_isError_();
	else if( !strcmp(name, "ErrorCode") )
		ret = g_nErrorCode;
	else if( !strcmp(name, "RemainAmount") ){
		ret = PaPay_getRemainAmount_();
		//Log("RemainAmount=%d", ret);
	}
	else if( !strcmp(name, "BV") )
		ret = g_bBV;
	else if( !strcmp(name, "C10") )
		ret = g_dataCM.OUTABLE.C10;
	else if( !strcmp(name, "C50") )
		ret = g_dataCM.OUTABLE.C50;
	else if( !strcmp(name, "C100") )
		ret = g_dataCM.OUTABLE.C100;
	else if( !strcmp(name, "C500") )
		ret = g_dataCM.OUTABLE.C500;
	else if( !strcmp(name, "B1000") )
		ret = g_dataBV.OUTABLE.B1K;
	else if( !strcmp(name, "INC10") )
		ret = g_dataCM.IN.C10;
	else if( !strcmp(name, "INC50") )
		ret = g_dataCM.IN.C50;
	else if( !strcmp(name, "INC100") )
		ret = g_dataCM.IN.C100;
	else if( !strcmp(name, "INC500") )
		ret = g_dataCM.IN.C500;
	else if( !strcmp(name, "INB1000") ){
		ret = g_creditBV;
	}
	else Def_getCSUM(C10)
	else Def_getCSUM(C50)
	else Def_getCSUM(C100)
	else Def_getCSUM(C500)
	else if( !strcmp(name, "SUMB1000") ){
		ret = g_BV_TIN.B1K;
	}
	else Def_getCVal(TIN, C10)
	else Def_getCVal(TIN, C50)
	else Def_getCVal(TIN, C100)
	else Def_getCVal(TIN, C500)
	else if( !strcmp(name, "TINB1000") ){
		ret = g_BV_TIN.B1K;
	}
	else Def_getCVal(TOUT, C10)
	else Def_getCVal(TOUT, C50)
	else Def_getCVal(TOUT, C100)
	else Def_getCVal(TOUT, C500)

	else Def_getCVal(TUBE, C10)
	else Def_getCVal(TUBE, C50)
	else Def_getCVal(TUBE, C100)
	else Def_getCVal(TUBE, C500)
	else if( !strcmp(name, "TUBESUB") ){
		ret = g_TUBE_SUB;
	}
	else Def_getCVal(SAFE, C10)
	else Def_getCVal(SAFE, C50)
	else Def_getCVal(SAFE, C100)
	else Def_getCVal(SAFE, C500)
	else if( !strcmp(name, "CMInAble") )
		ret = (g_dataCM.Status & CMSTS_InAble)? 1: 0;
	else if( !strcmp(name, "CMInventory") )
		ret = (g_dataCM.Status & CMSTS_Inventory)? 1: 0;
	else if( !strcmp(name, "CMOutAble") )
		ret = (g_dataCM.Status & CMSTS_OutAble)? 1: 0;
	else if( !strcmp(name, "ReturnLever") )
		ret = (g_dataCM.Status & CMSTS_ReturnLever)? 1: 0;
	else if( !strcmp(name, "CMOutDone") )
		ret = (g_dataCM.Status & CMSTS_OutDone)? 1: 0;
	else if( !strcmp(name, "CMClearDone") )
		ret = (g_dataCM.Status & CMSTS_ClearDone)? 1: 0;
	else if( !strcmp(name, "CMDisableInventory") )
		ret = (g_dataCM.Status & CMSTS_DisableInventory)? 1: 0;
	else if( !strcmp(name, "CMChangeChange") )
		ret = (g_dataCM.Status & CMSTS_ChangeChange)? 1: 0;
	else if( !strcmp(name, "CMErrGeneric") )
		ret = (g_dataCM.Error & CMERR_Generic)? 1: 0;
	else if( !strcmp(name, "CMErrSafetySW") )
		ret = (g_dataCM.Error & CMERR_SafetySW)? 1: 0;
	else if( !strcmp(name, "BVInAble") )
		ret = (g_dataBV.Status & BVSTS_InAble)? 1: 0;
	else if( !strcmp(name, "BVCollecting") )
		ret = (g_dataBV.Status & BVSTS_Collecting)? 1: 0;
	else if( !strcmp(name, "BVNoSubsequent") )
		ret = (g_dataBV.Status & BVSTS_NoSubsequent)? 1: 0;
	else if( !strcmp(name, "BVOutDone") )
		ret = (g_dataBV.Status & BVSTS_OutDone)? 1: 0;
	else if( !strcmp(name, "BVClearDone") )
		ret = (g_dataBV.Status & BVSTS_ClearDone)? 1: 0;
	else if( !strcmp(name, "BVIdentifyProgress") )
		ret = (g_dataBV.Status & BVSTS_IdentifyProgress)? 1: 0;
	else if( !strcmp(name, "BVCollectingProgress") )
		ret = (g_dataBV.Status & BVSTS_CollectingProgress)? 1: 0;
	else if( !strcmp(name, "BVRefundProgress") )
		ret = (g_dataBV.Status & BVSTS_RefundProgress)? 1: 0;
	else if( !strcmp(name, "BVPullOut") )
		ret = (g_dataBV.Status & BVSTS_PullOut)? 1: 0;
	else if( !strcmp(name, "BVErrGeneric") )
		ret = (g_dataBV.Error & BVERR_Generic)? 1: 0;
	else if( !strcmp(name, "BVErrIdentify") )
		ret = (g_dataBV.Error & BVERR_Identify)? 1: 0;
	else if( !strcmp(name, "BVErrStacker") )
		ret = (g_dataBV.Error & BVERR_Stacker)? 1: 0;
	else if( !strcmp(name, "BVErrJam") )
		ret = (g_dataBV.Error & BVERR_Jam)? 1: 0;
	else if( !strcmp(name, "BVErrPayout") )
		ret = (g_dataBV.Error & BVERR_Payout)? 1: 0;
	else if( !strcmp(name, "BVErrBoxFull") )
		ret = (g_dataBV.Error & BVERR_BoxFull)? 1: 0;

	return ret;
}

#define Def_setCVal(data_,type_)\
	if( !strcmp(name, #data_ #type_) ){\
		g_CM_##data_.type_ = value;\
		ret = 1;\
	}
int PaPay_setInt(const char *name,int value)
{
#if Enable_DebugLog
	//Log("setInt(%s,%d)", name, value);
#endif /*Enable_DebugLog*/
	//if( !g_ftHandle )
	//	return 0;
	int ret = 0;
	if( !strcmp(name, "PaymentAmount") ){
		g_nPaymentAmount = value;
		ret = 1;
	}
#if Enable_PaLog
	else if( !strcmp(name, "LogPort") ){
		if( !g_bRun ){
			if( !g_bPaLog )
				g_bPaLog = PaLog_init();
			if( !g_msg )
				g_msg = PaLog_create();
			PaLog_setPort( g_msg, value );
			ret = 1;
		}
	}
#endif /*Enable_PaLog*/
	return ret;
}
const char *PaPay_getString(const char *name)
{
	const char *ret = "";
	if( !strcmp(name, "Error") )
		ret = PaPay_getErrorString_();
	return ret;
}
int PaPay_setString(const char *name,const char *value)
{
#if Enable_DebugLog
	//Log("setString(%s,%s)", name, value);
#endif /*Enable_DebugLog*/
	int ret = 0;
#if Enable_PaLog
	if( !strcmp(name, "LogName") ){
		if( !g_bRun ){
			if( !g_bPaLog )
				g_bPaLog = PaLog_init();
			if( !g_msg )
				g_msg = PaLog_create();
			PaLog_setName( g_msg, value );
			ret = 1;
		}
	}
	else if( !strcmp(name, "LogIP") ){
		if( !g_bRun ){
			if( !g_bPaLog )
				g_bPaLog = PaLog_init();
			if( !g_msg )
				g_msg = PaLog_create();
			PaLog_setIP( g_msg, value );
			ret = 1;
		}
	}
#endif /*Enable_PaLog*/
	else if( !strcmp(name, "Folder") ){
		str2_cpy( g_folder, value );
		ret = 1;
	}

	return ret;
}
int PaPay_exec(const char *name)
{
#if Enable_DebugLog
	//Log("exec(%s)", name);
#endif /*Enable_DebugLog*/
	if( !g_ftHandle )
		return 0;
	if( m_nExec != PaPayExec_Ready )
		return 0;
	if( !strcmp(name, "TradeStart") ){
		m_nExec = PaPayExec_TradeStart;
		return 1;
	}
	else if( !strcmp(name, "Pay") ){
		m_nExec = PaPayExec_Pay;
		return 1;
	}
	else if( !strcmp(name, "PayBack") ){
		m_nExec = PaPayExec_PayBack;
		return 1;
	}
	else if( !strcmp(name, "InitCredit") ){
		m_nExec = PaPayExec_InitCredit;
		return 1;
	}
	return 0;
}
#ifdef __cplusplus
}
#endif

