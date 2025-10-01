#usr/env python

#This is a python implimentation and minor extension of seff feature for slurm https://slurm.schedmd.com/
# this is currently in a developmental/experimental version not for production use.
# @Author: Lars Eklund, Uppmax

import argparse
import sys
import math
from pyslurm import Jobs, slurmdb_jobs, db, config
#import pyslurm

def time2str(seconds):
    days = seconds // 86400
    seconds %= 86400
    hours = seconds // 3600
    seconds %= 3600
    minutes = seconds // 60
    seconds %= 60

    return f"{days}-{hours:02}:{minutes:02}:{seconds:02}" if days else f"{hours:02}:{minutes:02}:{seconds:02}"

def kbytes2str(kbytes):
    if kbytes == 0:
        return "0.00 MB"
    units = ['KB', 'MB', 'GB', 'TB', 'PB', 'EB']
    exp = min(int(math.log(kbytes, 1024)), len(units) - 1)
    return f"{kbytes / (1024 ** exp):.2f} {units[exp]}"

def get_job_info(job_id, debug=False,all=False):
    slurm_config = config().get()
    cluster_name = slurm_config.get('cluster_name', 'unkown')
    print (f"{cluster_name } searching for jobs")
    job_data = Jobs.load()

    if job_id not in job_data:
        if all:
            print("checking the data base please be patient ...")
            print("Trying the new DB")
            cur_job = db.Job.load(job_id)
            if cur_job:
                print("found job")
            else:
                print("Job not found.", file=sys.stderr)
                sys.exit(2)
        else:
            print("Job not found.", file=sys.stderr)
            sys.exit(2)

    job_stat = cur_job.stats.to_dict()
    job_step_stat = cur_job.stats.to_dict()
    job_info = cur_job.to_dict()
    #add stepstats how to acces?

    print(job_info)
    print("****")
    print(job_stat)
    print("----")
    job_name=job_info.get('name','Unknown')
    user = job_info.get('user_name', 'Unknown')
    account= job_info.get('account', 'Unknown')
    group = job_info.get('group_name', 'Unknown')
    state = job_info.get('state', 'Unknown')
    ncpus = job_info.get('num_cpus', 1)
    nnodes = job_info.get('num_nodes', 1)
    partition=job_info.get('partition', 'Unknown')
    reqmem = job_info.get('memory', 0) * 1024  # Convert MB to KB
    walltime = job_info.get('run_time', 0)
    exit_status = job_info.get('exit_code', 0)
    total_cpu_time = job_info.get('total_cpu_time', 1)
    memory_used = job_stat.get('resident_memory', 1)

    if debug:
        print(f"Slurm data: {job_id} {user} {group} {state} {cluster_name} {ncpus} {nnodes} {reqmem} {walltime} {memory_used} {exit_status}")

    print(f"Job ID: {job_id}")
    print(f"job Name:{job_name}")
    print(f"Cluster: {cluster_name}")
    print(f"Partition: {partition}")
    print(f"User/Group: {user}/{group}")
    print(f"specified account: {account}")
    print(f"State: {state} (exit code {exit_status})" if state not in ["PENDING", "RUNNING"] else f"State: {state}")

    if ncpus > 1:
        print(f"Nodes: {nnodes}")
        print(f"Cores per node: {ncpus // nnodes}")
    else:
        print(f"Cores: {ncpus}")

    if state not in ["PENDING"]:
        core_walltime = walltime * ncpus
        cpu_efficiency = (total_cpu_time / core_walltime * 100) if core_walltime else 0.0

        print(f"CPU Utilized: {time2str(total_cpu_time)}")
        print(f"CPU Efficiency: {cpu_efficiency:.2f}% of {time2str(core_walltime)} core-walltime")
        print(f"Job Wall-clock time: {time2str(walltime)}")
        print(f"Memory Utilized: {kbytes2str(memory_used)}")

        allocmem = reqmem * nnodes  # Assuming allocation per node
        mem_efficiency = (memory_used / allocmem * 100) if allocmem else 0.0
        print(f"Memory Efficiency: {mem_efficiency:.2f}% of {kbytes2str(allocmem)}")
    else:
        print("Efficiency not available for jobs in the PENDING state.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch Slurm job details.")
    parser.add_argument("job_id", type=int, help="Job ID to query")
    parser.add_argument("-d", "--debug", action="store_true", help="Enable debug mode")
    parser.add_argument("-v", "--version", action="store_true", help="Show version and exit")
    parser.add_argument("-a", "--all",action="store_true", help="Use the slurm_db to querry all varing migth be slow")
    args = parser.parse_args()

    if args.version:
        print("seff Version 2.1")
        sys.exit(0)

    get_job_info(args.job_id,args.debug,args.all)
