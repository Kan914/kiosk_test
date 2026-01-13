/*
*/
//#include "stdafx.h"
#include "PaLog.h"
#include "str2.h"
//#include "util.h"

#ifdef _MSC_VER
#include <winsock.h>
#define SocketError() WSAGetLastError()
#else
#include <stdio.h>
#include <string.h>
#include <netdb.h>
#include <sys/ioctl.h>
#include <arpa/inet.h>
#include <unistd.h>
#include <errno.h>
//#include <sys/types.h>
//#include <sys/stat.h>
#include <fcntl.h>

#define ioctlsocket ioctl
#define closesocket ::close
#define SocketError() errno
#define WSAEWOULDBLOCK EWOULDBLOCK
#define WSATRY_AGAIN EAGAIN
#define SOCKET int
#define INVALID_SOCKET -1
#endif/*_MSC_VER*/

static void setSocketError(const char *api)
{
	printf( "%s:%d\n", api, SocketError() );
}

class PaLog {
public:
	PaLog(){
		str2_clr( m_name );
		str2_clr( m_ip );
		m_port = -1;

		m_socketno = INVALID_SOCKET;
		m_update = 0;
	}
	int setName(const char *name)
	{
		str2_cpy( m_name, name );
		//m_update = 1;
		return 1;
	}
	int setIP(const char *ip)
	{
		str2_cpy( m_ip, ip );
		m_update = 1;
		return 1;
	}
	int setPort(int port)
	{
		m_port = port;
		m_update = 1;
		return 1;
	}
	int open()
	{
		if( !m_ip[0] )
			return 0;
		const char *ip = &m_ip[0];

		m_socketno = socket(PF_INET, SOCK_DGRAM, 0);
		if( m_socketno == INVALID_SOCKET ){
			setSocketError("socket");
			return 0;
		}

		struct hostent *hostent ;
		memset( &m_to, 0, sizeof(struct sockaddr_in) );
		m_to.sin_family = AF_INET ;
		if( (hostent = gethostbyname( ip )) == NULL )
		{
			setSocketError("gethostbyname");
			return 0;
		}
		memcpy( &m_to.sin_addr, hostent->h_addr, hostent->h_length );
		m_to.sin_port = htons( m_port );
		fcntl(m_socketno, F_SETFL, O_NONBLOCK); 

		return 1;
	}
	void close()
	{
		if( m_socketno != INVALID_SOCKET ){
			closesocket( m_socketno );
			m_socketno = INVALID_SOCKET;
		}
	}
	int send(const char *msg)
	{
		if( m_update ){
			this->close();
			if( !this->open() )
				return 0;
			m_update = 0;
		}
		int send_size = (int)strlen( msg );
		int ret = sendto( m_socketno, (char *)msg, send_size, 0,
			(struct sockaddr *)&m_to, sizeof(m_to) );
		if( ret != send_size )
		{
			setSocketError("sendto");
			return 0;
		}
		return 1;
	}
	int recv(std::vector<char> &result)
	{
		if( m_update ){
			this->close();
			if( !this->open() )
				return 0;
			m_update = 0;
		}
		int buff_size = 4096;
		result.resize( buff_size+1 );

		socklen_t fromlen;
		struct sockaddr_in from;

		fromlen = sizeof( from );
		int rcount = recvfrom( m_socketno, (char *)&result[0], buff_size, 0,
			(struct sockaddr *)&from, &fromlen);
		if( rcount < 0 ){
			str2_clr( result );
			setSocketError("recvfrom");
			return 0;
		}
		result[rcount] = '\0';
		return 1;
	}
	std::vector<char> m_name;
	std::vector<char> m_ip;
	int m_port;
	SOCKET m_socketno;
	struct sockaddr_in m_to;
	int m_update;
};

/////////////////////////////////////////////////////////////////////////////
int PaLog_init()
{
#ifdef _MSC_VER
	WSADATA wsaData;

	/* Winsock init */
	int ret = WSAStartup(MAKEWORD(1, 1), &wsaData);
	if( ret != 0 ){
		fputs("can't use socket\n", stdout);
		return 0;
	}
	//printf("Winsock Version is %d.%d\n", HIBYTE(wsaData.wVersion), LOBYTE(wsaData.wVersion));
#endif/*_MSC_VER*/
	return 1;
}

void PaLog_term()
{
#ifdef _MSC_VER
	WSACleanup();
#endif/*_MSC_VER*/
}

/////////////////////////////////////////////////////////////////////////////
PaLog *PaLog_create()
{
	PaLog *ptr = new PaLog;
	return ptr;
}
void PaLog_destroy(PaLog *ptr)
{
	delete ptr;
}
int PaLog_setName(PaLog *ptr,const char *name)
{
	return ptr->setName( name );
}
int PaLog_setIP(PaLog *ptr,const char *ip)
{
	return ptr->setIP( ip );
}
int PaLog_setPort(PaLog *ptr,int port)
{
	return ptr->setPort( port );
}
int PaLog_open(PaLog *ptr)
{
	return ptr->open();
}
void PaLog_close(PaLog *ptr)
{
	return ptr->close();
}
int PaLog_send(PaLog *ptr,const char *msg)
{
	return ptr->send( msg );
}
int PaLog_recv(PaLog *ptr,std::vector<char> &result)
{
	return ptr->recv( result );
}
int PaLog_sendMessage(PaLog *ptr,const char *msg)
{
	std::vector<char> buff;
	str2_clr( buff );

	str2_cat( buff, '{' );
	str2_cat( buff, '"' );
	str2_cat( buff, "set_msg" );
	str2_cat( buff, '"' );
	str2_cat( buff, ':' );

	str2_cat( buff, '"' );
	if( ptr->m_name[0] ){
		str2_cat( buff, &ptr->m_name[0] );
		str2_cat( buff, ':' );
	}
	str2_cat( buff, msg );
	str2_cat( buff, '"' );

	str2_cat( buff, '}' );

	ptr->send( &buff[0] );

	ptr->recv( buff );
	return 1;
}

