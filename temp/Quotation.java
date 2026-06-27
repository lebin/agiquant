/**
 * Project Name: tsquant-base-model
 * File Name: Quotation.java
 * Package Name: cn.tsquant.model.data
 * Date: 2023/08/15 13:09:15 +0800
 * Copyright (c) 2022-2023,  LIEBIN ZHENG All Rights Reserved.
 *
 */

package cn.tsquant.model.data;

import static cn.tsquant.core.constant.CommConstant.COMMA;

import java.math.BigDecimal;
import java.util.Date;

import org.hibernate.annotations.Comment;

import cn.hutool.core.annotation.Alias;
import cn.hutool.core.date.DateUtil;
import cn.tsquant.core.enums.Exchange;
import cn.tsquant.core.enums.SecType;
import cn.tsquant.model.base.BaseLog;
import jakarta.persistence.Column;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.MappedSuperclass;
import jakarta.persistence.Transient;
import lombok.Data;
import lombok.EqualsAndHashCode;

/**
 * Description: 行情报价记录 <br/>
 * 
 * Date: 2023/08/15 13:09:15 <br/>
 * @author ZhengLieBin
 */
@Data
@EqualsAndHashCode(callSuper = false)
@MappedSuperclass
public class Quotation extends Kline {

	private static final long serialVersionUID = 7498828866823187957L;

    /**
     * 最新成交价
     */
    @Column(precision = 13, scale = 6)
    @Comment("最新成交价")
    private BigDecimal price;
    
    /**
     * 前一个报价的时间
     */
    @Transient
    private BigDecimal prePrice;
    
    @Transient
    private boolean isOldQuotation = false;
    
    /**
     * 第一档买方报价
     */
    @Transient
    private BigDecimal buyPrice;
    
    /**
     * 第一档买方报价的数量
     */
    @Transient
    private BigDecimal buyVolume;

    /**
     * 第一档卖方报价
     */
    @Transient
    private BigDecimal sellPrice;
    
    /**
     * 第一档卖方报价的数量
     */
    @Transient
    private BigDecimal sellVolume;
    
    /**
     * 前持仓量(期货专用)
     */
    @Column(precision = 15, scale = 0)
    @Comment("前持仓量")
    @Alias("前持仓量")
    @Transient
    private BigDecimal preHoldingVolume = BigDecimal.ZERO;
    
    /**
     * 当天最大持仓量(期货专用)
     */
    @Column(precision = 15, scale = 0)
    @Comment("最大持仓量")
    @Alias("最大持仓量")
    @Transient
    private BigDecimal maxHoldingVolume = BigDecimal.ZERO;
    
    /**
     * 前1个交易日期
     */
    @Column
    @Comment("前1个交易日期")
    private Date preDate;
    
    /**
     * 前前收盘价
     */
    @Column(precision = 13, scale = 6)
    @Comment("前前收")
    @Alias("前前收")
    private BigDecimal prePreClose;
    
    /**
     * 前前平均价(前前结算价)
     */
    @Column(precision = 13, scale = 6)
    @Comment("前前均")
    @Alias("前前均")
    private BigDecimal prePreAverage;
    
    /**
     * 总股本数
     */
    @Column(precision = 12, scale = 0)
    @Comment("总股本数")
    @Alias("总股本数")
    private BigDecimal totalShares;
    
    /**
     * 流通股本数
     */
    @Column(precision = 12, scale = 0)
    @Comment("流通股本数")
    @Alias("流通股本数")
    private BigDecimal tradableShares;
    
    /**
     * 流通股比率
     */
    @Column(precision = 5, scale = 4)
    @Comment("流通股比率")
    @Alias("流通股比率")
    private BigDecimal tradableRatio;
    
    /**
     * 总市值
     */
    @Column(precision = 16, scale = 0)
    @Comment("总市值")
    @Alias("总市值")
    private BigDecimal totalAmount;
    
    /**
     * 流通市值
     */
    @Column(precision = 16, scale = 0)
    @Comment("流通市值")
    @Alias("流通市值")
    private BigDecimal tradableAmount;
    
    /**
     * 市净率
     */
    @Column(precision = 8, scale = 4)
    @Comment("市净率")
    @Alias("市净")
    private BigDecimal pb;
    
    /**
     * 市盈率
     */
    @Column(precision = 8, scale = 4)
    @Comment("市盈率")
    @Alias("市盈")
    private BigDecimal pe;
    
    
    @Override
	public String toString() {
		//"日期,代码,交易所,品种,合约,最新,前收,开盘,最高,最低,收盘,平均,前均,前高,前低,涨跌,均价涨跌,换手率,成交量,持仓量,仓差,成交金额,持仓市值,涨跌幅度,均价涨跌幅度,,振动价格,振动幅度,"
		StringBuffer sbBuffer = new StringBuffer();
//		sbBuffer.append(getDateStr()).append(COMMA);
		sbBuffer.append(DateUtil.formatDateTime(getDate())).append(COMMA);
		sbBuffer.append(getSecCode()).append(COMMA);
//		sbBuffer.append(getExchange()).append(COMMA);
		sbBuffer.append(getHoldingChange()).append(COMMA);
		sbBuffer.append(getPrice()).append(COMMA);
		sbBuffer.append(getPreClose()).append(COMMA);
		sbBuffer.append(getOpen()).append(COMMA);
		sbBuffer.append(getHighest()).append(COMMA);
		sbBuffer.append(getLowest()).append(COMMA);
		sbBuffer.append(getClose()).append(COMMA);
		sbBuffer.append(getAverage()).append(COMMA);
		sbBuffer.append(getPreAverage()).append(COMMA);
//		sbBuffer.append(getPreHighest()).append(COMMA);
//		sbBuffer.append(getPreLowest()).append(COMMA);
		sbBuffer.append(getTurnoverRate()).append(COMMA);
		sbBuffer.append(getTurnoverVolume()).append(COMMA);
		sbBuffer.append(getHoldingVolume()).append(COMMA);
		sbBuffer.append(getTurnoverAmount()).append(COMMA);
		sbBuffer.append(getHoldingAmount()).append(COMMA);
		sbBuffer.append(getChangeValue()).append(COMMA);
		sbBuffer.append(getAvgChangeValue()).append(COMMA);
		sbBuffer.append(getVibrateValue()).append(COMMA);
		sbBuffer.append(getChangeRate()).append(COMMA);
		sbBuffer.append(getAvgChangeRate()).append(COMMA);
		sbBuffer.append(getVibrateRate()).append(COMMA);
		sbBuffer.append(getSecType());
//		600010,sse,1.6,null,1.6,1.61,1.59,1.61,1.5992,null,null,null,null,null,null,0.0007,22401900,31497121187,35824958,5037019620225.0400,s
		return sbBuffer.toString();
	}

}

