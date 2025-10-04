import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import io
from typing import List

# 设置页面配置
st.set_page_config(
    page_title="智能盘点计划生成器",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

class BrandInfo:
    def __init__(self, name: str, quantity: float):
        self.name = name
        self.quantity = quantity
        self.assigned_day = 0

class GroupInfo:
    def __init__(self, name: str, member_count: int):
        self.name = name
        self.member_count = member_count
        self.assigned_days = 0
        self.start_day = 0

class InventoryPlanner:
    def __init__(self):
        self.brand_data = []
        self.group_data = []
        self.daily_workload = [0.0] * 20
        self.daily_brands = [[] for _ in range(20)]
    
    def read_brand_data(self, df: pd.DataFrame):
        """从DataFrame读取品牌数据"""
        self.brand_data = []
        
        for _, row in df.iterrows():
            if pd.notna(row.iloc[0]) and pd.notna(row.iloc[1]):
                try:
                    brand_name = str(row.iloc[0])
                    quantity = float(row.iloc[1])
                    brand = BrandInfo(name=brand_name, quantity=quantity)
                    self.brand_data.append(brand)
                except (ValueError, TypeError):
                    continue
        
        if not self.brand_data:
            raise Exception("没有找到有效的品牌数据")
        
        self._sort_brands_by_quantity()
    
    def read_group_data(self, df: pd.DataFrame):
        """从DataFrame读取分组数据"""
        self.group_data = []
        
        for _, row in df.iterrows():
            if pd.notna(row.iloc[0]):
                try:
                    group_name = str(row.iloc[0])
                    member_count = 1
                    
                    if pd.notna(row.iloc[1]):
                        try:
                            member_count = int(float(row.iloc[1]))
                        except (ValueError, TypeError):
                            member_count = 1
                    
                    group = GroupInfo(name=group_name, member_count=member_count)
                    self.group_data.append(group)
                except Exception:
                    continue
        
        if not self.group_data:
            raise Exception("没有找到有效的分组数据")
    
    def _sort_brands_by_quantity(self):
        """按数量降序排序品牌"""
        self.brand_data.sort(key=lambda x: x.quantity, reverse=True)
    
    def assign_brands_to_days(self):
        """分配品牌到天（使用贪心算法）"""
        self.daily_workload = [0.0] * 20
        self.daily_brands = [[] for _ in range(20)]
        
        for brand in self.brand_data:
            min_day = self._find_min_workload_day()
            brand.assigned_day = min_day
            self.daily_workload[min_day] += brand.quantity
            self.daily_brands[min_day].append(brand.name)
    
    def _find_min_workload_day(self) -> int:
        """找到工作量最小的一天"""
        min_day = 0
        min_workload = self.daily_workload[0]
        
        for i in range(1, 20):
            if self.daily_workload[i] < min_workload:
                min_day = i
                min_workload = self.daily_workload[i]
        
        return min_day
    
    def assign_groups_to_days(self):
        """分配组到天"""
        if not self.group_data:
            raise Exception("没有分组数据可供分配")
        
        total_members = sum(group.member_count for group in self.group_data)
        
        if total_members == 0:
            raise Exception("总人数不能为0")
        
        # 重置分配天数
        for group in self.group_data:
            group.assigned_days = 0
            group.start_day = 0
        
        # 计算每组应分配的天数
        remaining_days = 20
        
        # 先分配整数部分
        for group in self.group_data:
            group.assigned_days = int((group.member_count / total_members) * 20)
            remaining_days -= group.assigned_days
        
        # 分配剩余天数
        while remaining_days > 0:
            assigned = False
            for group in self.group_data:
                expected_days = (group.member_count / total_members) * 20
                if expected_days - group.assigned_days > 0.001:
                    group.assigned_days += 1
                    remaining_days -= 1
                    assigned = True
                    if remaining_days <= 0:
                        break
            if not assigned or remaining_days <= 0:
                break
        
        # 设置每组的开始天数
        current_day = 0
        for group in self.group_data:
            group.start_day = current_day
            current_day += group.assigned_days
    
    def generate_output_plan(self):
        """生成输出计划"""
        plan_data = []
        base_date = datetime(datetime.now().year, datetime.now().month, 5)
        
        for day in range(20):
            current_date = base_date + timedelta(days=day)
            date_str = current_date.strftime("%m月%d日")
            
            # 获取该天的组
            group_name = ""
            for group in self.group_data:
                if group.start_day <= day < group.start_day + group.assigned_days:
                    group_name = group.name
                    break
            
            # 获取该天的品牌列表
            brand_list = "、".join(self.daily_brands[day])
            
            plan_data.append({
                '日期': date_str,
                '分配组': group_name,
                '盘点品牌': brand_list
            })
        
        plan_df = pd.DataFrame(plan_data)
        
        # 生成统计信息
        stats_data = []
        for day in range(20):
            group_name = plan_df.iloc[day]['分配组']
            member_count = self._get_group_member_count(group_name)
            
            avg_workload = "N/A"
            if member_count > 0:
                avg_workload = round(self.daily_workload[day] / member_count, 2)
            
            stats_data.append({
                '日期': f"第{day+1}天",
                '总数量': round(self.daily_workload[day], 2),
                '平均每人数量': avg_workload
            })
        
        stats_df = pd.DataFrame(stats_data)
        
        return plan_df, stats_df
    
    def _get_group_member_count(self, group_name: str) -> int:
        """获取组的成员数量"""
        for group in self.group_data:
            if group.name == group_name:
                return group.member_count
        return 0

def main():
    # 应用标题
    st.title("📊 智能盘点计划生成器")
    st.markdown("---")
    
    # 侧边栏
    st.sidebar.title("使用说明")
    st.sidebar.info("""
    **使用方法：**
    1. 上传品牌数据和分组数据
    2. 点击生成盘点计划
    3. 查看并下载结果
    
    **数据格式要求：**
    - 品牌数据：品牌名称、品牌数量
    - 分组数据：组名、组人数
    - 支持Excel或CSV格式
    """)
    
    # 创建两列布局
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📦 品牌数据上传")
        brand_file = st.file_uploader(
            "上传品牌数据文件",
            type=['xlsx', 'xls', 'csv'],
            key="brand"
        )
        
        if brand_file is not None:
            try:
                if brand_file.name.endswith('.csv'):
                    brand_df = pd.read_csv(brand_file)
                else:
                    brand_df = pd.read_excel(brand_file)
                
                st.success(f"成功读取品牌数据，共 {len(brand_df)} 行")
                st.dataframe(brand_df.head(), use_container_width=True)
                
            except Exception as e:
                st.error(f"读取品牌数据失败: {e}")
        else:
            st.info("请上传品牌数据文件（Excel或CSV格式）")
    
    with col2:
        st.subheader("👥 分组数据上传")
        group_file = st.file_uploader(
            "上传分组数据文件",
            type=['xlsx', 'xls', 'csv'],
            key="group"
        )
        
        if group_file is not None:
            try:
                if group_file.name.endswith('.csv'):
                    group_df = pd.read_csv(group_file)
                else:
                    group_df = pd.read_excel(group_file)
                
                st.success(f"成功读取分组数据，共 {len(group_df)} 行")
                st.dataframe(group_df.head(), use_container_width=True)
                
            except Exception as e:
                st.error(f"读取分组数据失败: {e}")
        else:
            st.info("请上传分组数据文件（Excel或CSV格式）")
    
    # 生成计划按钮
    st.markdown("---")
    st.subheader("🚀 生成盘点计划")
    
    if st.button("生成盘点计划", type="primary", use_container_width=True):
        if brand_file is None or group_file is None:
            st.error("请先上传品牌数据和分组数据文件")
        else:
            try:
                # 读取数据
                if brand_file.name.endswith('.csv'):
                    brand_df = pd.read_csv(brand_file)
                else:
                    brand_df = pd.read_excel(brand_file)
                
                if group_file.name.endswith('.csv'):
                    group_df = pd.read_csv(group_file)
                else:
                    group_df = pd.read_excel(group_file)
                
                # 生成计划
                planner = InventoryPlanner()
                
                with st.spinner("正在生成盘点计划..."):
                    planner.read_brand_data(brand_df)
                    planner.read_group_data(group_df)
                    planner.assign_brands_to_days()
                    planner.assign_groups_to_days()
                    plan_df, stats_df = planner.generate_output_plan()
                
                # 显示结果
                st.success("盘点计划生成完成！")
                
                # 显示计划表格
                st.subheader("📅 盘点计划表")
                st.dataframe(plan_df, use_container_width=True)
                
                # 显示统计信息
                st.subheader("📈 工作量统计")
                st.dataframe(stats_df, use_container_width=True)
                
                # 下载功能
                st.subheader("📥 下载结果")
                
                # 创建下载数据
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='openpyxl') as writer:
                    plan_df.to_excel(writer, sheet_name='盘点计划', index=False)
                    stats_df.to_excel(writer, sheet_name='统计信息', index=False)
                
                output.seek(0)
                
                st.download_button(
                    label="下载完整盘点计划 (Excel)",
                    data=output,
                    file_name=f"盘点计划_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
                
                # 显示一些统计图表
                st.subheader("📊 工作量分布")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    # 每日工作量柱状图
                    chart_data = pd.DataFrame({
                        '日期': [f'第{i+1}天' for i in range(20)],
                        '工作量': planner.daily_workload
                    })
                    st.bar_chart(chart_data.set_index('日期'))
                
                with col2:
                    # 组分配情况
                    group_summary = []
                    for group in planner.group_data:
                        group_summary.append({
                            '组名': group.name,
                            '分配天数': group.assigned_days,
                            '人数': group.member_count
                        })
                    
                    if group_summary:
                        group_df_summary = pd.DataFrame(group_summary)
                        st.dataframe(group_df_summary, use_container_width=True)
                
            except Exception as e:
                st.error(f"生成盘点计划时出错: {str(e)}")
    
    # 模板下载区域
    st.markdown("---")
    st.subheader("📋 数据模板下载")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # 品牌数据模板
        brand_template = pd.DataFrame({
            '品牌名称': ['品牌A', '品牌B', '品牌C', '品牌D', '品牌E'],
            '品牌数量': [1000, 800, 600, 400, 300]
        })
        
        st.download_button(
            label="下载品牌数据模板",
            data=brand_template.to_csv(index=False).encode('utf-8'),
            file_name="品牌数据模板.csv",
            mime="text/csv",
            use_container_width=True
        )
        st.dataframe(brand_template, use_container_width=True)
    
    with col2:
        # 分组数据模板
        group_template = pd.DataFrame({
            '组名': ['第一组', '第二组', '第三组'],
            '组人数': [5, 3, 2]
        })
        
        st.download_button(
            label="下载分组数据模板",
            data=group_template.to_csv(index=False).encode('utf-8'),
            file_name="分组数据模板.csv",
            mime="text/csv",
            use_container_width=True
        )
        st.dataframe(group_template, use_container_width=True)

if __name__ == "__main__":
    main()