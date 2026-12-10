#include "GZIP.hpp"
#include "Heap.hpp"

#include <limits>
#include <zlib.h>

namespace CppProject
{
	BoolType Gzip::Decompress(const QString& filename, QByteArray& dst)
	{
	#if OS_WINDOWS
		gzFile gzIn = gzopen_w(filename.toStdWString().c_str(), "rb8");
	#else
		gzFile gzIn = gzopen(filename.toStdString().c_str(), "rb8");
	#endif
		if (!gzIn)
		{
			WARNING("Could not decompress file " + filename + ": gzopen failed");
			return false;
		}

		while (true)
		{
			const IntType bufferSize = 1024;
			IntType offset = dst.size();
			if (offset > std::numeric_limits<int>::max() - bufferSize)
			{
				gzclose(gzIn);
				WARNING("Could not decompress file " + filename + ": output exceeds QByteArray capacity");
				return false;
			}
			dst.resize(dst.size() + bufferSize);
			int bytesRead = gzread(gzIn, dst.data() + offset, bufferSize);
			if (bytesRead < 0)
			{
				int errorCode = Z_OK;
				const char* error = gzerror(gzIn, &errorCode);
				QString errorMessage = error ? QString::fromLocal8Bit(error) : "unknown gzip read error";
				dst.resize(offset);
				gzclose(gzIn);
				WARNING("Could not decompress file " + filename + ": " + errorMessage);
				return false;
			}
			dst.resize(offset + bytesRead);
			if (bytesRead == 0)
				break;
		}
		int closeResult = gzclose(gzIn);
		if (closeResult != Z_OK)
		{
			WARNING("Could not decompress file " + filename + ": gzclose failed");
			return false;
		}
		return true;
	}

	BoolType Gzip::Decompress(const QString& src, const QString& dst)
	{
	#if OS_WINDOWS
		gzFile gzIn = gzopen_w(src.toStdWString().c_str(), "rb8");
	#else
		gzFile gzIn = gzopen(src.toStdString().c_str(), "rb8");
	#endif
		if (!gzIn)
		{
			WARNING("Could not decompress file " + src + ": gzopen failed");
			return false;
		}

		QFile file(dst);
		AddPerms(file);
		if (!file.open(QFile::WriteOnly))
		{
			gzclose(gzIn);
			WARNING("Could not decompress file " + src + ": " + file.errorString());
			return false;
		}

		char buf[1024];
		while (true)
		{
			int len = gzread(gzIn, buf, sizeof(buf));
			if (len < 0)
			{
				int errorCode = Z_OK;
				const char* error = gzerror(gzIn, &errorCode);
				QString errorMessage = error ? QString::fromLocal8Bit(error) : "unknown gzip read error";
				gzclose(gzIn);
				file.close();
				file.remove();
				WARNING("Could not decompress file " + src + ": " + errorMessage);
				return false;
			}
			if (len == 0)
				break;

			qint64 written = 0;
			while (written < len)
			{
				qint64 count = file.write(buf + written, len - written);
				if (count <= 0)
				{
					QString errorMessage = file.errorString();
					gzclose(gzIn);
					file.close();
					file.remove();
					WARNING("Could not decompress file " + src + ": " + errorMessage);
					return false;
				}
				written += count;
			}
		}

		int closeResult = gzclose(gzIn);
		if (closeResult != Z_OK || !file.flush())
		{
			file.close();
			file.remove();
			WARNING("Could not decompress file " + src + ": output write failed");
			return false;
		}
		return true;
	}

	BoolType Gzip::Decompress(const char* src, IntType size, QByteArray& dst)
	{
		if (!src || size <= 0 || size > std::numeric_limits<int>::max())
			return false;

		dst.resize(size);

		z_stream strm = {};
		strm.next_in = (Bytef*)src;
		strm.avail_in = size;
		strm.zalloc = Z_NULL;
		strm.zfree = Z_NULL;

		if (inflateInit(&strm) != Z_OK)
			return false;

		struct InflateCleanup
		{
			z_stream* stream;
			~InflateCleanup()
			{
				if (stream)
					inflateEnd(stream);
			}
			int Finish()
			{
				z_stream* current = stream;
				stream = nullptr;
				return inflateEnd(current);
			}
		} cleanup{ &strm };

		while (true)
		{
			if (strm.total_out >= (IntType)dst.size())
			{
				IntType currentSize = dst.size();
				IntType growth = std::max<IntType>(1, currentSize / 2);
				if (currentSize > std::numeric_limits<int>::max() - growth)
					return false;
				dst.resize(currentSize + growth);
			}

			strm.next_out = (Bytef*)(dst.data() + strm.total_out);
			strm.avail_out = dst.size() - strm.total_out;

			uInt previousInput = strm.avail_in;
			uInt previousOutput = strm.avail_out;
			int err = inflate(&strm, Z_SYNC_FLUSH);
			if (err == Z_STREAM_END)
				break;
			else if (err != Z_OK ||
				(previousInput == strm.avail_in && previousOutput == strm.avail_out) ||
				(strm.avail_in == 0 && strm.avail_out > 0))
				return false;
		}

		if (cleanup.Finish() != Z_OK)
			return false;

		dst.resize(strm.total_out);
		return true;
	}

	BoolType Gzip::Compress(const QByteArray& src, const QString& dst)
	{
	#if OS_WINDOWS
		gzFile gzOut = gzopen_w(dst.toStdWString().c_str(), "wb8");
	#else
		gzFile gzOut = gzopen(dst.toStdString().c_str(), "wb8");
	#endif
		if (!gzOut)
		{
			WARNING("Could not compress file " + dst + ": gzopen failed");
			return false;
		}

		int bytesWritten = gzwrite(gzOut, src.constData(), src.size());
		int closeResult = gzclose(gzOut);
		if (bytesWritten != src.size() || closeResult != Z_OK)
		{
			WARNING("Could not compress file " + dst + ": gzip write failed");
			return false;
		}
		return true;
	}
}
