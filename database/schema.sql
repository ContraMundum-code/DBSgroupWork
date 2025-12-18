-- MySQL dump 10.13  Distrib 8.0.43, for Win64 (x86_64)
--
-- Host: gateway01.us-east-1.prod.aws.tidbcloud.com    Database: phd_scholarship_system
-- ------------------------------------------------------
-- Server version	8.0.11-TiDB-v7.5.2-serverless

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `application`
--

DROP TABLE IF EXISTS `application`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `application` (
  `application_id` int(11) NOT NULL AUTO_INCREMENT COMMENT '申请ID',
  `student_id` varchar(20) NOT NULL COMMENT '学号',
  `position_id` varchar(20) NOT NULL COMMENT '岗位ID',
  `application_time` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT '申请时间',
  `application_status` enum('待审核','已通过','已拒绝','已撤回') DEFAULT '待审核' COMMENT '申请状态',
  `personal_statement` text DEFAULT NULL COMMENT '个人陈述',
  `supervisor_feedback` text DEFAULT NULL COMMENT '负责人反馈',
  `created_at` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` timestamp DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`application_id`) /*T![clustered_index] CLUSTERED */,
  UNIQUE KEY `student_id` (`student_id`,`position_id`),
  KEY `fk_application_position` (`position_id`),
  CONSTRAINT `fk_application_student` FOREIGN KEY (`student_id`) REFERENCES `phd_scholarship_system`.`phd_student` (`student_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_application_position` FOREIGN KEY (`position_id`) REFERENCES `phd_scholarship_system`.`position` (`position_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin AUTO_INCREMENT=60001 COMMENT='岗位申请表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `application`
--

LOCK TABLES `application` WRITE;
/*!40000 ALTER TABLE `application` DISABLE KEYS */;
INSERT INTO `application` VALUES (1,'B170001','TA2024001','2025-12-13 10:11:52','待审核','我有丰富的数据库项目经验，GPA 3.82，希望能获得此助教岗位。',NULL,'2025-12-13 10:11:52','2025-12-13 10:11:52'),(2,'B170001','RA2024001','2025-12-13 10:11:52','待审核','对大数据分析有浓厚兴趣，曾参与相关科研项目。',NULL,'2025-12-13 10:11:52','2025-12-13 10:11:52'),(3,'B180002','TA2024001','2025-12-13 10:11:52','已通过','数据库课程成绩95分，有信心做好助教工作。',NULL,'2025-12-13 10:11:52','2025-12-13 10:11:52'),(4,'B180002','RA2024001','2025-12-13 10:11:52','待审核','有Python数据分析经验，希望参与科研项目。',NULL,'2025-12-13 10:11:52','2025-12-13 10:11:52'),(5,'B190003','TA2024002','2025-12-13 10:11:52','待审核','数据结构课程成绩优秀，编程能力强。',NULL,'2025-12-13 10:11:52','2025-12-13 10:11:52'),(6,'B200004','RA2024001','2025-12-13 10:11:52','待审核','虽然刚入学，但学习能力强，希望得到锻炼机会。',NULL,'2025-12-13 10:11:52','2025-12-13 10:11:52'),(7,'B200005','RA2024001','2025-12-13 10:11:52','已通过','综合成绩95.1分，有相关科研经验。',NULL,'2025-12-13 10:11:52','2025-12-15 16:04:57');
/*!40000 ALTER TABLE `application` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `course`
--

DROP TABLE IF EXISTS `course`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `course` (
  `course_code` varchar(20) NOT NULL COMMENT '课程代码',
  `course_name` varchar(100) NOT NULL COMMENT '课程名称',
  `course_type` varchar(10) DEFAULT NULL COMMENT '课程类型',
  `credit` decimal(3,1) NOT NULL COMMENT '学分',
  `created_at` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`course_code`) /*T![clustered_index] CLUSTERED */
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin COMMENT='课程基本信息表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `course`
--

LOCK TABLES `course` WRITE;
/*!40000 ALTER TABLE `course` DISABLE KEYS */;
INSERT INTO `course` VALUES ('INFO501','高级数据库系统','必修',3.0,'2025-12-13 10:12:16'),('INFO502','数据挖掘','必修',3.0,'2025-12-13 10:12:16'),('INFO503','信息检索','选修',2.0,'2025-12-13 10:12:16'),('INFO504','机器学习','选修',3.0,'2025-12-13 10:12:16'),('INFO505','自然语言处理','选修',2.0,'2025-12-13 10:12:16');
/*!40000 ALTER TABLE `course` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `course_score`
--

DROP TABLE IF EXISTS `course_score`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `course_score` (
  `score_id` int(11) NOT NULL AUTO_INCREMENT COMMENT '成绩ID',
  `student_id` varchar(20) NOT NULL COMMENT '学号',
  `course_code` varchar(20) NOT NULL COMMENT '课程代码',
  `semester` varchar(10) DEFAULT NULL COMMENT '学期',
  `score` decimal(5,2) DEFAULT NULL COMMENT '成绩(百分制)',
  `grade_point` decimal(3,2) DEFAULT NULL COMMENT '绩点',
  `created_at` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`score_id`) /*T![clustered_index] CLUSTERED */,
  UNIQUE KEY `student_id` (`student_id`,`course_code`,`semester`),
  KEY `fk_score_course` (`course_code`),
  CONSTRAINT `fk_score_student` FOREIGN KEY (`student_id`) REFERENCES `phd_scholarship_system`.`phd_student` (`student_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_score_course` FOREIGN KEY (`course_code`) REFERENCES `phd_scholarship_system`.`course` (`course_code`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin AUTO_INCREMENT=30001 COMMENT='课程成绩表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `course_score`
--

LOCK TABLES `course_score` WRITE;
/*!40000 ALTER TABLE `course_score` DISABLE KEYS */;
INSERT INTO `course_score` VALUES (1,'B170001','INFO501','2023秋',92.50,4.00,'2025-12-13 10:12:33'),(2,'B170001','INFO502','2023秋',88.00,3.70,'2025-12-13 10:12:33'),(3,'B170001','INFO503','2024春',95.00,4.00,'2025-12-13 10:12:33'),(4,'B180002','INFO501','2023秋',96.00,4.00,'2025-12-13 10:12:33'),(5,'B180002','INFO504','2024春',93.50,4.00,'2025-12-13 10:12:33'),(6,'B190003','INFO501','2024春',85.00,3.30,'2025-12-13 10:12:33'),(7,'B190003','INFO505','2024春',90.00,3.70,'2025-12-13 10:12:33'),(8,'B200005','INFO501','2024春',98.50,4.00,'2025-12-13 10:12:33'),(9,'B200005','INFO502','2024春',97.00,4.00,'2025-12-13 10:12:33'),(10,'B200005','INFO504','2024春',96.00,4.00,'2025-12-13 10:12:33');
/*!40000 ALTER TABLE `course_score` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `phd_student`
--

DROP TABLE IF EXISTS `phd_student`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `phd_student` (
  `student_id` varchar(20) NOT NULL COMMENT '学号',
  `user_id` int(11) NOT NULL DEFAULT '0',
  `name` varchar(50) NOT NULL COMMENT '姓名',
  `enrollment_year` int(11) NOT NULL COMMENT '入学年份',
  `major` varchar(100) DEFAULT NULL COMMENT '专业',
  `gender` enum('M','F') DEFAULT NULL COMMENT '性别',
  `archive_transferred` tinyint(1) DEFAULT '1' COMMENT '档案是否转入',
  `is_full_time` tinyint(1) DEFAULT '1' COMMENT '是否全日制',
  `has_salary` tinyint(1) DEFAULT '0' COMMENT '是否享受工资待遇',
  `is_delayed` tinyint(1) DEFAULT '0' COMMENT '是否延期',
  `supervisor_id` varchar(20) DEFAULT NULL COMMENT '导师工号',
  `student_status` enum('在读','休学','退学','毕业') DEFAULT '在读' COMMENT '学生状态',
  `current_gpa` decimal(3,2) DEFAULT NULL COMMENT '当前GPA',
  `comprehensive_score` decimal(5,2) DEFAULT NULL COMMENT '综合成绩',
  `created_at` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` timestamp DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`student_id`) /*T![clustered_index] CLUSTERED */,
  UNIQUE KEY `user_id` (`user_id`),
  CONSTRAINT `fk_student_user` FOREIGN KEY (`user_id`) REFERENCES `phd_scholarship_system`.`user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin COMMENT='博士生信息表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `phd_student`
--

LOCK TABLES `phd_student` WRITE;
/*!40000 ALTER TABLE `phd_student` DISABLE KEYS */;
INSERT INTO `phd_student` VALUES ('B170001',194222,'张三',2017,'信息管理','M',1,1,0,0,'T001','在读',3.82,92.50,'2025-12-13 10:10:39','2025-12-16 07:14:47'),('B180002',151296,'李四',2018,'信息管理','M',1,1,0,0,'T002','在读',3.91,88.30,'2025-12-13 10:10:39','2025-12-16 07:14:47'),('B190003',173812,'王五',2019,'信息管理','F',1,1,0,0,'T003','在读',3.75,76.80,'2025-12-13 10:10:39','2025-12-16 07:14:47'),('B200004',415173,'赵六',2020,'信息管理','F',1,1,0,0,'T001','在读',3.68,71.20,'2025-12-13 10:10:39','2025-12-16 07:14:47'),('B200005',554430,'钱七',2020,'信息管理','M',1,1,0,0,'T002','在读',3.95,95.10,'2025-12-13 10:10:39','2025-12-16 07:14:47');
/*!40000 ALTER TABLE `phd_student` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `position`
--

DROP TABLE IF EXISTS `position`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `position` (
  `position_id` varchar(20) NOT NULL COMMENT '岗位ID',
  `position_name` varchar(100) NOT NULL COMMENT '岗位名称',
  `position_type` enum('助教','助研') NOT NULL COMMENT '岗位类型',
  `publisher_id` varchar(20) NOT NULL COMMENT '发布老师ID',
  `publish_status` enum('草稿','已发布','已关闭') DEFAULT '草稿' COMMENT '发布状态',
  `publish_time` timestamp NULL DEFAULT NULL COMMENT '发布时间',
  `academic_year` varchar(9) NOT NULL COMMENT '学年',
  `required_count` int(11) NOT NULL DEFAULT '1' COMMENT '需求人数',
  `workload_requirement` decimal(5,2) DEFAULT NULL COMMENT '要求工作量(小时/年)',
  `salary_amount` decimal(10,2) DEFAULT NULL COMMENT '奖学金金额(元/年)',
  `description` text DEFAULT NULL COMMENT '岗位描述',
  `requirements` text DEFAULT NULL COMMENT '申请要求',
  `contact_info` varchar(500) DEFAULT NULL COMMENT '联系信息',
  `created_at` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` timestamp DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`position_id`) /*T![clustered_index] CLUSTERED */,
  KEY `fk_position_teacher` (`publisher_id`),
  KEY `idx_position_year` (`academic_year`),
  CONSTRAINT `fk_position_teacher` FOREIGN KEY (`publisher_id`) REFERENCES `phd_scholarship_system`.`teacher` (`teacher_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin COMMENT='岗位信息表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `position`
--

LOCK TABLES `position` WRITE;
/*!40000 ALTER TABLE `position` DISABLE KEYS */;
INSERT INTO `position` VALUES ('J2025001','数据分析助研','助研','T001','草稿','2025-12-15 23:38:09','2025-2026',2,NULL,5000.00,'协助实验室完成数据分析工作',NULL,NULL,'2025-12-15 15:38:09','2025-12-15 15:38:09'),('RA2024001','大数据分析研究助理','助研','T003','已发布','2024-09-01 14:00:00','2024-2025',2,200.00,36000.00,'参与国家自然科学基金项目\"大数据环境下信息分析方法研究\"，负责数据清洗、算法实现和实验分析。','1. 有Python/R编程经验\n2. 对数据分析感兴趣\n3. 有科研经历者优先',NULL,'2025-12-13 10:11:35','2025-12-13 10:11:35'),('RA2024002','知识图谱构建研究助理','助研','T001','草稿',NULL,'2024-2025',1,180.00,32000.00,'参与企业合作项目，构建领域知识图谱，需要完成知识抽取、关系挖掘等工作。','1. 了解自然语言处理基础\n2. 有Python编程能力\n3. 学习能力强',NULL,'2025-12-13 10:11:35','2025-12-13 10:11:35'),('TA2024001','《数据库系统》课程助教','助教','T001','已发布','2024-08-15 09:00:00','2024-2025',2,160.00,30000.00,'协助《数据库系统》课程教学，包括批改作业、答疑辅导、实验指导等。','1. 信息管理专业博士生\n2. 数据库相关课程成绩优秀\n3. 每周能工作8-10小时',NULL,'2025-12-13 10:11:35','2025-12-13 10:11:35'),('TA2024002','《数据结构》课程助教','助教','T002','已发布','2024-08-20 10:00:00','2024-2025',1,120.00,24000.00,'协助《数据结构》课程教学，主要负责编程作业批改和实验课辅导。','1. 编程能力较强\n2. 熟悉C++/Java\n3. 责任心强，有耐心',NULL,'2025-12-13 10:11:35','2025-12-13 10:11:35');
/*!40000 ALTER TABLE `position` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `research_achievement`
--

DROP TABLE IF EXISTS `research_achievement`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `research_achievement` (
  `achievement_id` int(11) NOT NULL AUTO_INCREMENT COMMENT '成果ID',
  `student_id` varchar(20) NOT NULL COMMENT '学号',
  `achievement_type` varchar(20) NOT NULL COMMENT '成果类型',
  `title` varchar(500) NOT NULL COMMENT '成果标题',
  `publication_source` varchar(200) DEFAULT NULL COMMENT '发表源',
  `author_rank` int(11) DEFAULT NULL COMMENT '作者排名',
  `total_authors` int(11) DEFAULT NULL COMMENT '总作者数',
  `publication_date` date DEFAULT NULL COMMENT '发表日期',
  `created_at` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`achievement_id`) /*T![clustered_index] CLUSTERED */,
  KEY `fk_achievement_student` (`student_id`),
  CONSTRAINT `fk_achievement_student` FOREIGN KEY (`student_id`) REFERENCES `phd_scholarship_system`.`phd_student` (`student_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin AUTO_INCREMENT=30001 COMMENT='科研成果表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `research_achievement`
--

LOCK TABLES `research_achievement` WRITE;
/*!40000 ALTER TABLE `research_achievement` DISABLE KEYS */;
INSERT INTO `research_achievement` VALUES (1,'B170001','论文','基于深度学习的数据库性能优化研究','《计算机学报》',1,3,'2023-06-15','2025-12-13 10:13:16'),(2,'B170001','论文','分布式查询处理优化算法','CIKM 2023',2,4,'2023-10-20','2025-12-13 10:13:16'),(3,'B170001','专利','一种数据库索引优化方法','国家发明专利',1,2,'2023-08-10','2025-12-13 10:13:16'),(4,'B170001','项目','国家自然科学基金重点项目','NSFC',3,5,'2023-01-01','2025-12-13 10:13:16'),(5,'B180002','论文','大数据环境下的隐私保护研究','《软件学报》',1,2,'2024-02-28','2025-12-13 10:13:16'),(6,'B180002','项目','教育部人文社科项目','MOE',2,4,'2023-03-15','2025-12-13 10:13:16'),(7,'B200005','论文','基于Transformer的跨模态检索','SIGIR 2024',1,3,'2024-07-10','2025-12-13 10:13:16'),(8,'B200005','获奖','全国大学生数据挖掘竞赛','CCF',1,3,'2024-05-20','2025-12-13 10:13:16');
/*!40000 ALTER TABLE `research_achievement` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `scholarship`
--

DROP TABLE IF EXISTS `scholarship`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `scholarship` (
  `scholarship_id` int(11) NOT NULL AUTO_INCREMENT COMMENT '奖学金ID',
  `student_id` varchar(20) NOT NULL COMMENT '学号',
  `position_id` varchar(20) DEFAULT NULL COMMENT '关联岗位ID',
  `academic_year` varchar(9) NOT NULL COMMENT '学年',
  `required_workload` decimal(5,2) DEFAULT NULL COMMENT '要求工作量(小时/年)',
  `completed_workload` decimal(5,2) DEFAULT NULL COMMENT '完成工作量(小时/年)',
  `base_amount` decimal(10,2) NOT NULL COMMENT '基准金额(元)',
  `adjustment_amount` decimal(10,2) DEFAULT '0' COMMENT '调整金额(元)',
  `actual_amount` decimal(10,2) DEFAULT NULL COMMENT '实际发放金额(元)',
  `payment_status` enum('待发放','已发放','发放失败') DEFAULT '待发放' COMMENT '发放状态',
  `payment_date` date DEFAULT NULL COMMENT '发放日期',
  `adjustment_reason` text DEFAULT NULL COMMENT '调整原因',
  `statistics_period_start` date DEFAULT NULL COMMENT '统计周期开始日期',
  `statistics_period_end` date DEFAULT NULL COMMENT '统计周期结束日期',
  `statistics_time` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT '统计时间',
  `created_at` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` timestamp DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`scholarship_id`) /*T![clustered_index] CLUSTERED */,
  UNIQUE KEY `student_id` (`student_id`,`academic_year`),
  KEY `fk_scholarship_position` (`position_id`),
  CONSTRAINT `fk_scholarship_student` FOREIGN KEY (`student_id`) REFERENCES `phd_scholarship_system`.`phd_student` (`student_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_scholarship_position` FOREIGN KEY (`position_id`) REFERENCES `phd_scholarship_system`.`position` (`position_id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin AUTO_INCREMENT=30001 COMMENT='奖学金发放表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `scholarship`
--

LOCK TABLES `scholarship` WRITE;
/*!40000 ALTER TABLE `scholarship` DISABLE KEYS */;
INSERT INTO `scholarship` VALUES (1,'B180002','TA2024001','2023-2024',120.00,125.50,24000.00,500.00,24500.00,'已发放','2024-07-05','超额完成工作量5.5小时','2023-07-01','2024-06-30','2025-12-13 10:20:04','2025-12-13 10:20:04','2025-12-13 10:20:04'),(2,'B170001','RA2024001','2023-2024',200.00,185.00,36000.00,-1800.00,34200.00,'已发放','2024-07-10','未完成工作量15小时','2023-07-01','2024-06-30','2025-12-13 10:20:04','2025-12-13 10:20:04','2025-12-13 10:20:04');
/*!40000 ALTER TABLE `scholarship` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `teacher`
--

DROP TABLE IF EXISTS `teacher`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `teacher` (
  `teacher_id` varchar(20) NOT NULL COMMENT '工号',
  `user_id` int(11) NOT NULL DEFAULT '0',
  `name` varchar(50) NOT NULL COMMENT '姓名',
  `title` varchar(50) DEFAULT NULL COMMENT '职称',
  `department` varchar(100) DEFAULT NULL COMMENT '所在院系',
  `office_phone` varchar(20) DEFAULT NULL COMMENT '办公室电话',
  `created_at` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`teacher_id`) /*T![clustered_index] CLUSTERED */,
  UNIQUE KEY `user_id` (`user_id`),
  CONSTRAINT `fk_teacher_user` FOREIGN KEY (`user_id`) REFERENCES `phd_scholarship_system`.`user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin COMMENT='老师信息表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `teacher`
--

LOCK TABLES `teacher` WRITE;
/*!40000 ALTER TABLE `teacher` DISABLE KEYS */;
INSERT INTO `teacher` VALUES ('T001',526633,'王教授','教授','信息管理系','010-62780001','2025-12-13 10:11:01'),('T002',969873,'李教授','教授','信息管理系','010-62780002','2025-12-13 10:11:01'),('T003',269467,'张副教授','副教授','信息管理系','010-62780003','2025-12-13 10:11:01');
/*!40000 ALTER TABLE `teacher` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `training_progress`
--

DROP TABLE IF EXISTS `training_progress`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `training_progress` (
  `progress_id` int(11) NOT NULL AUTO_INCREMENT COMMENT '进度ID',
  `student_id` varchar(20) NOT NULL COMMENT '学号',
  `milestone_name` varchar(100) NOT NULL COMMENT '环节名称',
  `milestone_type` enum('开题报告','中期考核','预答辩','答辩') NOT NULL COMMENT '环节类型',
  `required_by_year` int(11) DEFAULT NULL COMMENT '要求完成年份',
  `planned_date` date DEFAULT NULL COMMENT '计划日期',
  `actual_date` date DEFAULT NULL COMMENT '实际日期',
  `completion_status` enum('未开始','进行中','已完成','延期') DEFAULT '未开始' COMMENT '完成状态',
  `completion_score` decimal(5,2) DEFAULT NULL COMMENT '完成评分',
  `created_at` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` timestamp DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`progress_id`) /*T![clustered_index] CLUSTERED */,
  KEY `fk_progress_student` (`student_id`),
  CONSTRAINT `fk_progress_student` FOREIGN KEY (`student_id`) REFERENCES `phd_scholarship_system`.`phd_student` (`student_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin AUTO_INCREMENT=30001 COMMENT='培养环节完成情况表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `training_progress`
--

LOCK TABLES `training_progress` WRITE;
/*!40000 ALTER TABLE `training_progress` DISABLE KEYS */;
INSERT INTO `training_progress` VALUES (1,'B170001','博士开题报告','开题报告',NULL,'2020-12-01','2020-12-15','已完成',92.50,'2025-12-13 10:13:29','2025-12-13 10:13:29'),(2,'B170001','中期考核','中期考核',NULL,'2022-06-01','2022-06-10','已完成',88.00,'2025-12-13 10:13:29','2025-12-13 10:13:29'),(3,'B170001','预答辩','预答辩',NULL,'2024-09-01',NULL,'进行中',NULL,'2025-12-13 10:13:29','2025-12-13 10:13:29'),(4,'B180002','博士开题报告','开题报告',NULL,'2021-05-01','2021-05-20','已完成',90.00,'2025-12-13 10:13:29','2025-12-13 10:13:29'),(5,'B180002','中期考核','中期考核',NULL,'2023-12-01',NULL,'进行中',NULL,'2025-12-13 10:13:29','2025-12-13 10:13:29'),(6,'B190003','博士开题报告','开题报告',NULL,'2022-10-01','2022-10-30','已完成',85.50,'2025-12-13 10:13:29','2025-12-13 10:13:29'),(7,'B200005','博士开题报告','开题报告',NULL,'2024-12-01',NULL,'未开始',NULL,'2025-12-13 10:13:29','2025-12-13 10:13:29');
/*!40000 ALTER TABLE `training_progress` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `user`
--

DROP TABLE IF EXISTS `user`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `user` (
  `user_id` int(11) NOT NULL AUTO_INCREMENT,
  `username` varchar(20) NOT NULL COMMENT '用户名',
  `password_hash` varchar(255) NOT NULL COMMENT '密码哈希',
  `user_type` enum('student','teacher','admin') NOT NULL COMMENT '用户类型',
  `email` varchar(100) DEFAULT NULL COMMENT '邮箱',
  `phone` varchar(20) DEFAULT NULL COMMENT '联系电话',
  `active` tinyint(1) DEFAULT '1',
  `last_login` timestamp NULL DEFAULT NULL COMMENT '最后登录时间',
  `created_at` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`user_id`) /*T![clustered_index] CLUSTERED */,
  UNIQUE KEY `username` (`username`),
  KEY `idx_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin AUTO_INCREMENT=60001 COMMENT='统一用户认证表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `user`
--

LOCK TABLES `user` WRITE;
/*!40000 ALTER TABLE `user` DISABLE KEYS */;
INSERT INTO `user` VALUES (1,'admin','scrypt:32768:8:1$fLTdSkKalncMz2YK$57dc20a4a43f39835efe1803797802d1dd2782ef1df6c7da9adecd340c2f8bc840883d076a9ffef851c424e2d9c0c67d4f6dd91a86cfc6c2712b77cfcefb800c','admin','admin@university.edu.cn','13800000001',1,NULL,'2025-12-13 10:09:26'),(2,'zhangsan','scrypt:32768:8:1$Dv4YYKrGXXNFSRAK$1ac24bdd7e69bda32a3148f9a4565b033c7a07294335bb98b56ea7eb40204014c2e266af2da2baf3a9a3f808facc0e24ebe2b602069302fb95da7fbb7314b2e4','student','zhangsan@stu.university.edu.cn','13800138001',1,'2025-12-15 16:52:34','2025-12-13 10:09:26'),(3,'lisi','scrypt:32768:8:1$49pXx7u0F3kS46R0$23c8f18755e2d96b0c3419b7fffd3e9ddc6f73f5f42b67d2e37abab7f31111c6911fe802321c249c5daf6d8aff3b7b17076785ad8ce8f0750dc7e79af8f8ebe5','student','lisi@stu.university.edu.cn','13800138002',1,NULL,'2025-12-13 10:09:26'),(4,'wangwu','scrypt:32768:8:1$22tDSAQg4SsNodFJ$3cacf2163cffa0808dae064ab90642f27d8286eee8a112a57e1d4680195a8fbf4913b95c7b2d7fe2992b7a929ae32da83e16b580200e2f0c0ecae1025898831d','student','wangwu@stu.university.edu.cn','13800138003',1,NULL,'2025-12-13 10:09:26'),(5,'zhaoliu','scrypt:32768:8:1$bfoOFjTfP8Bx9jkC$3927965c2c4862d33654199782adb66b278588d89a017cbe74713352e72910f1d8ff64afed286bbb5f723c79581a2d3a4579f6a55c7f283629d00dfd2b59a07c','student','zhaoliu@stu.university.edu.cn','13800138004',1,NULL,'2025-12-13 10:09:26'),(6,'qianqi','scrypt:32768:8:1$p7j2b0tIlImY8X1L$2d1eb0171151af7051d91237e6a51522c858216a3ab673d796e3e8aca6144723e5ad539c63260b7bbcb98d7af0965fe13658a99f426b4dcdf342c135a226f439','student','qianqi@stu.university.edu.cn','13800138005',1,NULL,'2025-12-13 10:09:26'),(7,'B2025001','scrypt:32768:8:1$MgsdtmuHPJtbC7ZH$7e8fddcc0806d13b0293898da2a0773bd66b17936b1606e7adddd84553815126e8eab9194e61654e7660f73d2ffd320a388552a4085e72a541eaa9c4351989de','student',NULL,NULL,1,NULL,'2025-12-15 13:55:37'),(8,'wang_prof','scrypt:32768:8:1$qbhWc6bFs3oJ0BVf$4b5e212ac867af25147175211b67d6603604a947a494f3c11a341ce61139946b09ae1cbaffc6f7a27c506aba665bc3102a068044ce2f076370f817dc4b474f8b','teacher','wang@university.edu.cn','13800000002',1,'2025-12-15 17:42:56','2025-12-13 10:09:26'),(9,'li_prof','scrypt:32768:8:1$DK4PDNzIweJkmJbd$02de1041dea0ce5bc5c4ab60a31d39d66d20ef6baf5dfe389ef0f78431b363ebaad2de1baa79f5d8c7e7f43eefca3fe9773b4a9c1e0fcf5089d6f018b15a61db','teacher','li@university.edu.cn','13800000003',1,NULL,'2025-12-13 10:09:26'),(10,'zhang_prof','scrypt:32768:8:1$AAiBd9BPPGBIHS6B$3d6d99b0172a0a434ce281945a9a3dcc646718d6e809ce12b06e0fd577fd0d2a27c4a7176821fc64700cd75c816b1f73de82e199aec142b3ba14e538a90f94a7','teacher','zhang@university.edu.cn','13800000004',1,NULL,'2025-12-13 10:09:26'),(11,'testuser','scrypt:32768:8:1$ziFsyrJ5s19ThnuY$86d32d5f4990355b1b545f6ca316280a138dc60dddcb484905910011f0c465da2c5ac28c8247f2808239ca1948bd0361b164f2d86d8ec9c5d821d0c4601be47b','student',NULL,NULL,1,NULL,'2025-12-14 11:59:58'),(30002,'2400016648','scrypt:32768:8:1$7MKGKQ0oO6CaniVW$41a6b63090fd93dea96888d0112e619172678c464cfba78c294b5d7e6fe31602d2a7e33cd881b335c1ead06ede92feddec14830713784379d24620c6b060fd83','student',NULL,NULL,1,NULL,'2025-12-16 08:02:58');
/*!40000 ALTER TABLE `user` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `workload`
--

DROP TABLE IF EXISTS `workload`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `workload` (
  `workload_id` int(11) NOT NULL AUTO_INCREMENT COMMENT '工作量ID',
  `student_id` varchar(20) NOT NULL COMMENT '学号',
  `position_id` varchar(20) NOT NULL COMMENT '岗位ID',
  `work_date` date NOT NULL COMMENT '工作日期',
  `work_hours` decimal(4,2) NOT NULL COMMENT '工作时长(小时)',
  `work_content` text DEFAULT NULL COMMENT '工作内容',
  `workload_status` enum('待确认','已确认') DEFAULT '待确认' COMMENT '状态',
  `supervisor_comment` text DEFAULT NULL COMMENT '负责人评语',
  `work_attitude_score` int(11) DEFAULT NULL COMMENT '工作态度评分(1-5分)',
  `confirmed_by` varchar(50) DEFAULT NULL COMMENT '确认人',
  `confirmation_time` timestamp NULL DEFAULT NULL COMMENT '确认时间',
  `workload_year` int(11) GENERATED ALWAYS AS (case when month(`work_date`) >= 7 then year(`work_date`) else year(`work_date`) - 1 end) STORED COMMENT '工作量统计年度',
  `created_at` timestamp DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` timestamp DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`workload_id`) /*T![clustered_index] CLUSTERED */,
  KEY `fk_workload_student` (`student_id`),
  KEY `fk_workload_position` (`position_id`),
  KEY `idx_workload_student` (`student_id`,`work_date`),
  CONSTRAINT `fk_workload_student` FOREIGN KEY (`student_id`) REFERENCES `phd_scholarship_system`.`phd_student` (`student_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_workload_position` FOREIGN KEY (`position_id`) REFERENCES `phd_scholarship_system`.`position` (`position_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin AUTO_INCREMENT=30001 COMMENT='工作量记录表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `workload`
--

LOCK TABLES `workload` WRITE;
/*!40000 ALTER TABLE `workload` DISABLE KEYS */;
INSERT INTO `workload` (`workload_id`, `student_id`, `position_id`, `work_date`, `work_hours`, `work_content`, `workload_status`, `supervisor_comment`, `work_attitude_score`, `confirmed_by`, `confirmation_time`, `created_at`, `updated_at`) VALUES (1,'B180002','TA2024001','2024-09-10',4.00,'批改数据库作业50份','已确认',NULL,5,'王教授',NULL,'2025-12-13 10:13:43','2025-12-13 10:13:43'),(2,'B180002','TA2024001','2024-09-17',3.50,'课后答疑辅导','已确认',NULL,4,'王教授',NULL,'2025-12-13 10:13:43','2025-12-13 10:13:43'),(3,'B180002','TA2024001','2024-09-24',5.00,'准备实验课材料','已确认',NULL,5,'王教授',NULL,'2025-12-13 10:13:43','2025-12-13 10:13:43'),(4,'B180002','TA2024001','2024-10-08',4.50,'批改期中试卷','已确认',NULL,5,'王教授',NULL,'2025-12-13 10:13:43','2025-12-13 10:13:43'),(5,'B170001','RA2024001','2024-10-15',6.00,'数据清洗与预处理','已确认',NULL,4,'张副教授',NULL,'2025-12-13 10:13:43','2025-12-13 10:13:43'),(6,'B170001','RA2024001','2024-10-22',7.00,'算法实现与测试','待确认',NULL,NULL,NULL,NULL,'2025-12-13 10:13:43','2025-12-13 10:13:43');
/*!40000 ALTER TABLE `workload` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2025-12-17 22:48:36