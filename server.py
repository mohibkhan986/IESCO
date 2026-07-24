import paramiko
import os

def upload_sample_to_sftp(local_file, remote_dir, remote_filename):
    host = "sftp.smgs.iesco.com.pk"
    port = 22
    username = "oi_sftp_user"
    password = "Oi_sftp#92Lx!mTp7"

    if not os.path.exists(local_file):
        print(f"❌ Local file does not exist: {local_file}")
        return

    try:
        transport = paramiko.Transport((host, port))
        transport.connect(username=username, password=password)
        sftp = paramiko.SFTPClient.from_transport(transport)
        try:
            try:
                sftp.chdir(remote_dir)
            except IOError:
                sftp.mkdir(remote_dir)
                sftp.chdir(remote_dir)
            sftp.put(local_file, remote_filename)
            print(f"✅ Uploaded {local_file} to SFTP {remote_dir}/{remote_filename}")
        finally:
            sftp.close()
            transport.close()
    except Exception as e:
        print(f"❌ SFTP upload failed: {e}")

if __name__ == "__main__":
    upload_sample_to_sftp(
        r"E:\Synop_work\data\IESCO_Data\20251015\Actual_15102025.csv",
        "upload/meteorological-data",
        "Actual_15102025.csv"
    )