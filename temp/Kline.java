/**
 * Project Name: tsquant-base-api
 * File Name: Kline.java
 * Package Name: cn.tsquant.model.data
 * Date: 2022/07/07 12:51:48 +0800
 * Copyright (c) 2022-2023,  LIEBIN ZHENG All Rights Reserved.
 *
 */

package cn.tsquant.model.data;

import static cn.tsquant.core.constant.CommConstant.COMMA;

import java.io.Serializable;
import java.math.BigDecimal;
import java.util.Date;

import org.hibernate.annotations.Comment;

import cn.hutool.core.annotation.Alias;
import cn.hutool.core.date.DateUtil;
import cn.hutool.core.lang.Assert;
import cn.tsquant.core.constant.CommConstant;
import cn.tsquant.core.constant.DateFormat;
import cn.tsquant.core.enums.Exchange;
import cn.tsquant.core.enums.Period;
import cn.tsquant.core.enums.SecType;
import cn.tsquant.core.utils.NullStrUtils;
import jakarta.persistence.Column;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.MappedSuperclass;
import jakarta.persistence.Transient;
import lombok.Data;
import lombok.EqualsAndHashCode;

/**
 * ClassName: Kline <br/>
 * Description: K 线模型. <br/>
 * Date: 2022/07/07 12:51:48 <br/>
 *
 * @author ZhengLieBin
 */
@Data
@EqualsAndHashCode(callSuper = false)
@MappedSuperclass
public class Kline implements Serializable{
    

    private static final long serialVersionUID = 5922532792115986315L;

    /**
     * 唯一ID（由自动生成，规则为type+code+Period+date）
     */
    @Id
    @Column(length = 24)
    @Comment("唯一ID")
    private String kid;
    
    /**
     * K线日期
     */
    @Column
    @Comment("K线日期")
    private Date date;
    
    /**
     * 日期
     */
//    @Column(length = 8)
//    @Comment("日期")
    @Transient
    @Alias("日期")
    private String dateStr;
    
    /**
     * K线日期所在年份
     */
    @Column
    @Comment("K线日期所在年份")
    private short year;
    /**
     * K线日期所在月份
     */
    @Column(length = 2)
    @Comment("K线日期所在月份")
    private short month;
    /**
     * K线日期所在周数(按月)
     */
    @Column
    @Comment("K线日期所在周数(按月)")
    private short weekOfMonth;
    /**
     * K线日期所在周数(按年)
     */
    @Column
    @Comment("K线日期所在周数(按年)")
    private short weekOfYear;
    
    /**
     * K线日期所在周数所属年份
     */
    @Column
    @Comment("周数所属年份")
    private short weekYear;
    
    /**
     * K线日期所在日数（按周）
     */
    @Column
    @Comment("K线日期所在日数（按周）")
    private short dayOfWeek;
    
    /**
     * K线日期所在日数（按月）
     */
    @Column
    @Comment("K线日期所在日数（按月）")
    private short dayOfMonth;
    
    /**
     * K线日期所在日数（按年）
     */
    @Column
    @Comment("K线日期所在日数（按年）")
    private short dayOfYear;
    
    /**
     * K线周期
     * Ref: {@link cn.tsquant.core.enums.Period}
     */
//    @Column(length = 1)
    @Enumerated(EnumType.STRING)
    @Comment("K线周期")
    @Alias("周期")
    private Period period;
    
    /**
     * 交易所代码及名称枚举 - Exchange枚举值
     * 参考Exchange枚举值 {@link cn.tsquant.core.enums.Exchange}
     */
//    @Column(length = 6)
    @Enumerated(EnumType.STRING)
    @Comment("交易所")
    @Alias("交易所")
    private Exchange exchange;
    
    /**
     * 证券类型
     * 参考枚举{@link cn.tsquant.core.enums.SecType}
     */
//    @Column(length = 1)
    @Enumerated(EnumType.STRING)
    @Comment("证券类型")
    @Alias("类型")
    private SecType secType;

    /**
     * 证券代码（股票代码、期货品种代码+月份）
     */
    @Column(length = 12)
    @Comment("证券代码")
    @Alias("代码")
    private String secCode;
    
    /**
     * 证券名称（股票名称、期货名称、指数名称）
     */
    @Column(length = 50)
    @Comment("证券名称")
    @Alias("证券名称")
    private String name;
    
    /**
     * 开盘价
     */
    @Column(precision = 13, scale = 6)
    @Comment("开盘")
    @Alias("开盘")
    private BigDecimal open;
    
    /**
     * 最高价
     */
    @Column(precision = 13, scale = 6)
    @Comment("最高")
    @Alias("最高")
    private BigDecimal highest;
    /**
     * 最低价
     */
    @Column(precision = 13, scale = 6)
    @Comment("最低")
    @Alias("最低")
    private BigDecimal lowest;
    /**
     * 收盘价
     */
    @Column(precision = 13, scale = 6)
    @Comment("收盘")
    @Alias("收盘")
    private BigDecimal close;
    
    /**
     * 平均价（期货的结算价）
     */
    @Column(precision = 13, scale = 6)
    @Comment("平均")
    @Alias("平均")
    private BigDecimal average;
    
    /**
     * 中间价（开盘与收盘的中间价格）
     */
    @Column(precision = 13, scale = 6)
    @Comment("中间")
    @Alias("中间")
    private BigDecimal middle;
    
    /**
     * 前收盘价
     */
    @Column(precision = 13, scale = 6)
    @Comment("前收")
    @Alias("前收")
    private BigDecimal preClose;

    /**
     * 前平均价(前结算价)
     */
    @Column(precision = 13, scale = 6)
    @Comment("前均")
    @Alias("前均")
    private BigDecimal preAverage;

    /**
     * 收盘价涨跌
     */
    @Column(precision = 13, scale = 6)
    @Comment("收盘涨跌")
    @Alias("涨跌")
    private BigDecimal changeValue;
    
    /**
     * 平均价涨跌
     */
    @Column(precision = 13, scale = 6)
    @Comment("均价涨跌")
    @Alias("均价涨跌")
    private BigDecimal avgChangeValue;
    
    /**
     * 振动价格
     */
    @Column(precision = 13, scale = 6)
    @Comment("振动价格")
    @Alias("振动价格")
    private BigDecimal vibrateValue;
    
    /**
     * 涨跌百分比
     */
    @Column(precision = 8, scale = 4)
    @Comment("涨跌幅度")
    @Alias("涨跌幅度")
    private BigDecimal changeRate;
    
    /**
     * 平均价涨跌百分比
     */
    @Column(precision = 8, scale = 4)
    @Comment("均价涨跌幅度")
    @Alias("均价涨跌幅度")
    private BigDecimal avgChangeRate;
    
    /**
     * 振动幅度
     */
    @Column(precision = 8, scale = 4)
    @Comment("振动幅度")
    @Alias("振动幅度")
    private BigDecimal vibrateRate;
    
    /**
     * 成交量
     */
    @Column(precision = 18, scale = 0)
    @Comment("成交量")
    @Alias("成交量")
    private BigDecimal turnoverVolume = BigDecimal.ZERO;
    
    /**
     * 持仓量(流通股本数)
     */
    @Column(precision = 15, scale = 0)
    @Comment("持仓量(流通股本数)")
    @Alias("持仓量")
    private BigDecimal holdingVolume = BigDecimal.ZERO;
    
    /**
     * 仓差，即持仓变化量，常用于期货。股票的流通股票数变化量一般情况下为0
     */
    @Column(precision = 15, scale = 0)
    @Comment("仓差，即持仓变化量")
    @Alias("仓差")
    private BigDecimal holdingChange = BigDecimal.ZERO;
    
    /**
     * 换手率（成交量/前持仓量）
     * 注：周或月级为累计换手率
     */
    @Column(precision = 10, scale = 4)
    @Comment("换手率")
    @Alias("换手率")
    private BigDecimal turnoverRate = BigDecimal.ZERO;
    
    /**
     * 成交金额
     */
    @Column(precision = 18, scale = 0)
    @Comment("成交金额")
    @Alias("成交金额")
    private BigDecimal turnoverAmount = BigDecimal.ZERO;
    
    /**
     * 持仓市值(流通市值)
     */
    @Column(precision = 18, scale = 0)
    @Comment("持仓市值(流通市值)")
    @Alias("持仓市值")
    private BigDecimal holdingAmount = BigDecimal.ZERO;
    
    public Kline() {
//    	this(SecType.f);
    }
    
    public Kline(SecType secType) {
		this(Period.d, SecType.f);
	}
	
	public Kline(Period p, SecType secType) {
//		Assert.isTrue(secType == SecType.f || secType == SecType.i);
		setSecType(secType);
		setPeriod(p);
	}
	
	public Kline(Period p, SecType secType, String secCode) {
//		Assert.isTrue(secType == SecType.f || secType == SecType.i);
		this(p, secType);
		setSecCode(secCode);
	}
    
	@Override
	public String toString() {
		//"日期,代码,交易所,品种,合约,前收,前均,开盘,最高,最低,收盘,平均,涨跌,均价涨跌,换手率,成交量,持仓量,仓差,成交金额,持仓市值,涨跌幅度,均价涨跌幅度,,振动价格,振动幅度,"
		StringBuffer sbBuffer = new StringBuffer();
		sbBuffer.append(getDateStr()).append(COMMA);
		sbBuffer.append(getSecCode()).append(COMMA);
		sbBuffer.append(getExchange()).append(COMMA);
//		sbBuffer.append(getProductCode()).append(DOT);
//		sbBuffer.append(getContractCode()).append(DOT);
		sbBuffer.append(getPreClose()).append(COMMA);
		sbBuffer.append(getPreAverage()).append(COMMA);
		sbBuffer.append(getOpen()).append(COMMA);
		sbBuffer.append(getHighest()).append(COMMA);
		sbBuffer.append(getLowest()).append(COMMA);
		sbBuffer.append(getClose()).append(COMMA);
		sbBuffer.append(getAverage()).append(COMMA);
		sbBuffer.append(getChangeValue()).append(COMMA);
		sbBuffer.append(getAvgChangeValue()).append(COMMA);
		sbBuffer.append(getTurnoverRate()).append(COMMA);
		sbBuffer.append(getTurnoverVolume()).append(COMMA);
		sbBuffer.append(getHoldingVolume()).append(COMMA);
		sbBuffer.append(getHoldingChange()).append(COMMA);
		sbBuffer.append(getTurnoverAmount()).append(COMMA);
		sbBuffer.append(getHoldingAmount()).append(COMMA);
		sbBuffer.append(getChangeRate()).append(COMMA);
		sbBuffer.append(getAvgChangeRate()).append(COMMA);
		sbBuffer.append(getVibrateValue()).append(COMMA);
		sbBuffer.append(getVibrateRate()).append(COMMA);
		//"deliveryYear,deliveryMonth,year,month,weekOfMonth,weekOfYear,weekYear,dayOfWeek,dayOfMonth,dayOfYear";
//		sbBuffer.append(getDeliveryYear()).append(DOT);
//		sbBuffer.append(getDeliveryMonth()).append(DOT);
//		sbBuffer.append(getYear()).append(DOT);
//		sbBuffer.append(getMonth()).append(DOT);
//		sbBuffer.append(getWeekOfMonth()).append(DOT);
//		sbBuffer.append(getWeekOfYear()).append(DOT);
//		sbBuffer.append(getWeekYear()).append(DOT);
//		sbBuffer.append(getDayOfWeek()).append(DOT);
//		sbBuffer.append(getDayOfMonth()).append(DOT);
//		sbBuffer.append(getDayOfYear()).append(DOT);
		sbBuffer.append(getSecType()).append(COMMA);
		sbBuffer.append(getPeriod());
		
		return sbBuffer.toString();
	}
    
}

